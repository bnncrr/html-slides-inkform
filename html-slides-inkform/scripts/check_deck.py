#!/usr/bin/env python3
"""Check slide structure, source markup and the complete local resource graph."""
import argparse
import json
import math
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
KATEX = {"katex.min.css", "katex.min.js", "contrib/auto-render.min.js"}
CSS_URL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^()\s]+))\s*\)""", re.I)
CSS_IMPORT = re.compile(r"""@import\s+(?:"([^"]+)"|'([^']+)')""", re.I)
SRCSET_URL = re.compile(r"(?:^|,)\s*(data:[^\s]+|[^,\s]+)", re.I)
WALL_IMAGE_ORDERS = {
    ("style-person.webp", "style-building.webp", "style-conversation.webp",
     "style-paper.webp", "style-diptych.webp", "style-quad.webp"),
    ("scene-talk.webp", "scene-discuss.webp", "scene-prepare.webp",
     "scene-rehearse.webp", "scene-pin.webp", "scene-review.webp"),
}


@dataclass(eq=False)
class Node:
    tag: str
    attrs: dict = field(default_factory=dict)
    line: int = 0
    children: list = field(default_factory=list)

    def descendants(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.descendants()

    @property
    def classes(self):
        return self.attrs.get("class", "").split()

    @property
    def text(self):
        return "".join(x.text if isinstance(x, Node) else x for x in self.children)


class Tree(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node("")
        self.stack = [self.root]
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: v or "" for k, v in attrs}, self.getpos()[0])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, value):
        self.stack[-1].children.append(value)


class Resources:
    def __init__(self, root, issues):
        self.root = root
        self.issues = issues
        self.scanned = set()
        self.ids = {}

    def check_url(self, value, owner, *, anchor=False, parse_css=False):
        value = value.strip()
        if not value:
            self.issues.append(f"{owner.name}：资源地址为空")
            return None
        if value.lower().startswith("data:"):
            header, sep, payload = value.partition(",")
            if not sep or not payload:
                self.issues.append(f"{owner.name}：空 data URL")
            return None
        parts = urlsplit(value)
        if anchor and (parts.scheme in {"https", "http", "mailto"} or value.startswith("//")):
            return None
        if parts.scheme or parts.netloc or parts.path.startswith(("/", "\\")):
            self.issues.append(f"{owner.name}：禁止绝对路径或远程依赖 {value}")
            return None
        target = (owner.parent / unquote(parts.path)).resolve() if parts.path else owner
        if not target.is_relative_to(self.root) or not target.is_file() or not target.stat().st_size:
            self.issues.append(f"{owner.name}：资源越界、缺失或为零字节 {value}")
            return None
        suffix = target.suffix.lower()
        if parts.fragment and (not parts.path or suffix in {".html", ".htm", ".svg"}):
            if target not in self.ids:
                doc = Tree(target.read_text(encoding="utf-8"))
                self.ids[target] = {n.attrs["id"] for n in doc.root.descendants() if "id" in n.attrs}
            if unquote(parts.fragment) not in self.ids[target]:
                self.issues.append(f"{owner.name}：无对应 ID 的片段 {value}")
        if target not in self.scanned and (parse_css or suffix in {".css", ".svg", ".html", ".htm"}):
            self.scanned.add(target)
            raw = target.read_text(encoding="utf-8")
            if parse_css or suffix == ".css":
                self.css(raw, target)
            else:
                self.markup(list(Tree(raw).root.descendants()), target)
        return target

    def css(self, css, owner):
        source = re.sub(r"/\*[\s\S]*?\*/", "", css)
        self.check_css_urls(source, owner)
        for match in CSS_IMPORT.finditer(source):
            self.check_url(next(v for v in match.groups() if v is not None), owner, parse_css=True)

    def check_css_urls(self, source, owner):
        for match in CSS_URL.finditer(source):
            self.check_url(next(v for v in match.groups() if v is not None), owner)

    def markup(self, nodes, file):
        for node in nodes:
            a = node.attrs
            if node.tag in {"base", "iframe", "object", "embed"}:
                self.issues.append(f"{file.name}:{node.line}：禁止 <{node.tag}>")
            for key in ("src", "href", "poster", "xlink:href", "background"):
                if key in a:
                    is_css = node.tag == "link" and "stylesheet" in a.get("rel", "").lower().split()
                    self.check_url(a[key], file, anchor=node.tag == "a" and key == "href", parse_css=is_css)
            if "srcset" in a:
                matches = list(SRCSET_URL.finditer(a["srcset"]))
                if not matches:
                    self.issues.append(f"{file.name}:{node.line}：srcset 为空")
                for match in matches:
                    self.check_url(match[1], file)
            if "style" in a:
                self.css(a["style"], file)
            if node.tag == "style":
                self.css(node.text, file)
            for key in ("fill", "stroke", "filter", "mask", "clip-path", "marker-start", "marker-mid", "marker-end"):
                if key in a:
                    self.check_css_urls(a[key], file)


def check_chart(node):
    scripts = [x for x in node.descendants() if x.tag == "script" and x.attrs.get("type") == "application/json"]
    if len(scripts) != 1:
        raise ValueError("需要恰好一个 application/json 数据块")
    cfg = json.loads(scripts[0].text)
    if not isinstance(cfg, dict):
        raise ValueError("数据块必须是 JSON 对象")
    labels = cfg.get("labels")
    if not isinstance(labels, list) or not labels or any(not isinstance(x, str) or not x.strip() for x in labels):
        raise ValueError("labels 必须是非空字符串数组")
    kind = node.attrs.get("data-chart") or cfg.get("type", "line")
    count = len(labels)
    if kind not in ("line", "bar", "histogram", "donut", "pie"):
        raise ValueError(f"未知图表类型 {kind}")

    def numbers(values):
        if not isinstance(values, list) or len(values) != count or any(
            type(n) not in (int, float) or not math.isfinite(n) for n in values
        ):
            raise ValueError("数值必须有限且数量与 labels 相等")
        return values

    def bound(key):
        value = cfg.get(key)
        if key in cfg and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError(f"{key} 必须为有限数值")
        return value

    y_max, y_min, height = (bound(key) for key in ("yMax", "yMin", "height"))
    if height is not None and not 100 <= height <= 600:
        raise ValueError("height 范围为 100–600")
    if kind == "line":
        series = cfg.get("series")
        if not isinstance(series, list) or not 1 <= len(series) <= 2:
            raise ValueError("折线需要 1–2 组 series")
        rows = []
        for item in series:
            if not isinstance(item, dict) or (len(series) == 2 and not isinstance(item.get("name"), str)):
                raise ValueError("多组折线的 series 需要名称")
            rows.extend(numbers(item.get("values")))
        if ((y_min is not None and y_min > min(rows)) or (y_max is not None and y_max < max(rows)) or
            (y_max is not None and y_max <= (y_min if y_min is not None else min(0, min(rows))))):
            raise ValueError("纵轴范围必须包含全部数据且上下限不能相同")
    else:
        values = cfg.get("values")
        if values is None and kind in {"bar", "histogram"}:
            series = cfg.get("series")
            if isinstance(series, list) and len(series) == 1 and isinstance(series[0], dict):
                values = series[0].get("values")
        values = numbers(values)
        if min(values) < 0 or (y_max is not None and (y_max <= 0 or y_max < max(values))):
            raise ValueError("此图型需要非负值和有效纵轴")
        if kind == "bar" and count > 6:
            raise ValueError("柱图最多六类")
        if kind in {"donut", "pie"} and (count > 5 or not sum(values)):
            raise ValueError("环形图最多五项且合计必须大于零")


def has_math(slides):
    ignored = {"script", "style", "pre", "code", "textarea", "noscript"}
    def read(node):
        if node.tag in ignored:
            return ""
        return "".join(read(x) if isinstance(x, Node) else x for x in node.children)
    return any(re.search(r"\\[\[(]", read(n)) for n in slides)


def inspect(file, *, legacy=False):
    file = file.resolve()
    raw = file.read_text(encoding="utf-8")
    nodes = list(Tree(raw).root.descendants())
    html = next((n for n in nodes if n.tag == "html"), Node("html"))
    slides = [n for n in nodes if "slide" in n.classes]
    issues = []
    if not slides:
        issues.append("没有找到 .slide")
    specimen = html.attrs.get("data-deck") == "inkform-specimen"
    bundled = html.attrs.get("data-slides-bundle") == "single"
    singleton = any(n.attrs.get("id") == "chrome" for n in nodes) and any(n.attrs.get("id") == "pn" for n in nodes)
    id_list = [n.attrs["id"] for n in nodes if "id" in n.attrs]
    if len(id_list) != len(set(id_list)):
        issues.append("HTML 含重复 ID")
    if specimen and len(slides) != 28:
        issues.append("标本必须是 28 页")
    walls = [n for n in nodes if n.attrs.get("data-specimen") == "wall"]
    if (walls and not specimen) or (specimen and (len(slides) != 28 or walls != [slides[16]])):
        issues.append('data-specimen="wall" 只允许出现在 28 页标本的第 17 页')
    for i, slide in enumerate(slides, 1):
        inner = list(slide.descendants())
        h1 = [n for n in inner if n.tag == "h1"]
        if len(h1) != 1:
            issues.append(f"第 {i} 页应恰好有 1 个 h1，实有 {len(h1)}")
        chrome = [n for n in inner if "chrome" in n.classes]
        numbers = [n for h in chrome for n in h.descendants() if "page-number" in n.classes]
        if not (legacy and singleton and not chrome):
            if len(chrome) != 1 or len(numbers) != 1:
                issues.append(f"第 {i} 页缺少唯一的 .chrome .page-number")
            elif not legacy and re.sub(r"\s+", "", numbers[0].text) != f"{i:02}/{len(slides):02}":
                issues.append(f"第 {i} 页的 HTML 页码应为 {i:02} / {len(slides):02}")
        images = [n for n in inner if n.tag == "img"]
        wall = slide in walls
        for cls, expected in (("s-diptych", 2), ("s-triptych", 6 if wall else 3), ("s-quad", 4)):
            if cls not in slide.classes:
                continue
            if len(images) == expected:
                continue
            composite = [n for n in inner if n.tag == "figure" and n.attrs.get("data-panels") == str(expected)]
            if len(images) != 1 or len(composite) != 1 or images[0] not in list(composite[0].descendants()) or wall:
                issues.append(f"第 {i} 页 {cls} 需 {expected} 幅画面（复合图用 figure[data-panels=\"{expected}\"]）")
        if wall and ("s-triptych" not in slide.classes or
                     (not bundled and tuple(Path(urlsplit(n.attrs.get("src", "")).path).name for n in images)
                      not in WALL_IMAGE_ORDERS) or
                     len([n for n in inner if n.tag == "figcaption" and n.text.strip()]) != 6):
            issues.append(f"第 {i} 页的样张墙需按标本顺序含六张样图和六个标签")
        for src in (n for n in inner if "sources" in n.classes):
            if not legacy and not any("source-label" in n.classes for n in src.descendants()):
                issues.append(f"第 {i} 页参考资料区缺 .source-label")

    for node in nodes:
        if node.tag == "img" and (not node.attrs.get("alt", "").strip() or not (node.attrs.get("src") or node.attrs.get("srcset"))):
            issues.append(f"第 {node.line} 行图片必须有描述性 alt 和资源")
        if node.tag == "figure" and "chart" in node.classes:
            try:
                check_chart(node)
            except (ValueError, OverflowError) as exc:
                issues.append(f"第 {node.line} 行图表：{exc}")
    if not legacy:
        links = [n for n in nodes if n.tag == "link" and "stylesheet" in n.attrs.get("rel", "").lower().split()]
        print_styles = [n for n in links if Path(urlsplit(n.attrs.get("href", "")).path).name == "print.css"
                        and "print" in n.attrs.get("media", "").lower().split()]
        inline_print = any(n.tag == "style" and n.attrs.get("media") == "print" for n in nodes)
        if not print_styles and not (bundled and inline_print):
            issues.append("缺 print.css（media=print）")
    references = set()
    for node in nodes:
        key = {"script": "src", "link": "href"}.get(node.tag)
        if key and "/vendor/katex/" in "/" + node.attrs.get(key, ""):
            references.add(("/" + urlsplit(node.attrs[key]).path).split("/vendor/katex/", 1)[1])
    needs_katex = not legacy or has_math(slides)
    if needs_katex:
        if bundled:
            if "KaTeX license" not in raw or "data:font/woff2;base64," not in raw:
                issues.append("单文件缺 KaTeX 许可或内联字体")
        elif not KATEX <= references:
            issues.append("缺本地 KaTeX 文件：" + "、".join(sorted(KATEX - references)))
        elif not legacy:
            license_path = file.parent / "vendor/katex/LICENSE"
            if not license_path.is_file() or not license_path.stat().st_size:
                issues.append("缺 vendor/katex/LICENSE")
    graph = Resources(file.parent, issues)
    graph.scanned.add(file)
    graph.markup(nodes, file)
    return len(slides), issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    try:
        total, issues = inspect(args.index, legacy=args.legacy)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    if issues:
        parser.exit(1, "\n".join(issues) + f"\n静态检查失败：{len(issues)} 项\n")
    print(f"静态检查通过：{total} 页；页型、页码和本地资源合格")


if __name__ == "__main__":
    main()
