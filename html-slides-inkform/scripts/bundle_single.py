#!/usr/bin/env python3
"""Inline the deck runtime, KaTeX, fonts and images into one offline HTML file."""
from __future__ import annotations

import argparse
import base64
import mimetypes
import re
import sys
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
from check_deck import CSS_URL, SRCSET_URL, inspect

IMPORT = re.compile(
    r"""@import\s+(?:url\(\s*(?:"([^"]+)"|'([^']+)'|([^()\s]+))\s*\)|"([^"]+)"|'([^']+)')\s*([^;]*);""",
    re.I,
)


class Bundle:
    def __init__(self, root, include_images):
        self.root = root
        self.include_images = include_images
        self.cache = {}

    def file(self, url, owner):
        parts = urlsplit(url)
        if not parts.path or parts.scheme or parts.netloc:
            return None
        file = (owner.parent / unquote(parts.path)).resolve()
        if not file.is_relative_to(self.root) or not file.is_file() or not file.stat().st_size:
            raise ValueError(f"不能内联 {owner.name} 的资源 {url}")
        return file

    def uri(self, url, owner, stack):
        file = self.file(url, owner)
        if file is None:
            return url
        if file in stack:
            raise ValueError(f"资源循环引用：{file.name}")
        if file not in self.cache:
            mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            if file.suffix.lower() == ".woff2":
                mime = "font/woff2"
            if file.suffix.lower() in {".svg", ".html", ".htm"}:
                data = self.markup(file, stack | {file}).encode()
            else:
                data = file.read_bytes()
            self.cache[file] = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
        fragment = urlsplit(url).fragment
        return self.cache[file] + ("#" + fragment if fragment else "")

    def css(self, source, owner, stack):
        source = re.sub(r"/\*[\s\S]*?\*/", "", source)

        def inline_import(match):
            url = next(v for v in match.groups()[:-1] if v is not None)
            imported = self.file(url, owner)
            if imported is None or imported in stack:
                raise ValueError(f"无法内联 @import：{url}")
            media = match[6].strip()
            if media.startswith(("layer", "supports")):
                raise ValueError(f"单文件暂不支持带 layer / supports 的 @import：{url}")
            css = self.css(imported.read_text(encoding="utf-8"), imported, stack | {imported})
            return f"@media {media}{{\n{css}\n}}" if media else css

        source = IMPORT.sub(inline_import, source)
        return CSS_URL.sub(lambda m: 'url("' + self.uri(next(v for v in m.groups() if v is not None),
                                                      owner, stack) + '")', source)

    def markup(self, owner, stack, *, entry=False):
        text = owner.read_text(encoding="utf-8")
        parser = Markup(self, owner, text, stack, entry)
        parser.feed(text)
        parser.close()
        if parser.defer:
            parser.edits.append((parser.body_end, parser.body_end, "\n" + "\n".join(parser.defer) + "\n"))
        for start, end, replacement in sorted(parser.edits, reverse=True):
            text = text[:start] + replacement + text[end:]
        return text


class Markup(HTMLParser):
    def __init__(self, bundle, owner, raw, stack, entry):
        super().__init__(convert_charrefs=False)
        self.bundle, self.owner, self.stack, self.entry = bundle, owner, stack, entry
        self.edits, self.defer = [], []
        self.offsets = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.body_end = len(raw)
        self.inline_style = None
        self.inline_script = None
        self.raw = raw

    def position(self):
        row, column = self.getpos()
        return self.offsets[row - 1] + column

    @staticmethod
    def tag(name, attrs, close=">"):
        return "<" + name + "".join(
            f' {key}="{escape(value, quote=True)}"' if value is not None else f" {key}"
            for key, value in attrs.items()
        ) + close

    def handle_starttag(self, name, attrs):
        start = self.position()
        original = self.get_starttag_text()
        end = start + len(original)
        values = dict(attrs)
        if name == "style":
            self.inline_style = end
        if name == "script" and values.get("src"):
            if values.get("type", "").lower() == "module" or "async" in values:
                raise ValueError("单文件用经典脚本，以 defer 保留执行顺序")
            file = self.bundle.file(values.pop("src"), self.owner)
            if file is None:
                raise ValueError("单文件需要本地脚本文件")
            source = re.sub(r"</script", lambda _: r"<\/script", file.read_text(encoding="utf-8"), flags=re.I)
            deferred = "defer" in values
            values.pop("defer", None)
            code = self.tag(name, values) + "\n" + source + "\n</script>"
            if deferred:
                self.defer.append(code)
            self.inline_script = (start, "" if deferred else code)
            return
        if name == "link" and "stylesheet" in (values.get("rel") or "").lower().split():
            file = self.bundle.file(values.get("href", ""), self.owner)
            if file is None:
                raise ValueError("单文件需要本地 CSS 文件")
            css = self.bundle.css(file.read_text(encoding="utf-8"), file, self.stack | {file})
            media = {"media": values["media"]} if values.get("media") else {}
            self.edits.append((start, end, self.tag("style", media) + "\n" + css + "\n</style>"))
            return
        if name == "html" and self.entry:
            values["data-slides-bundle"] = "single"
        if "style" in values:
            values["style"] = self.bundle.css(values["style"], self.owner, self.stack)
        image = name in {"img", "source", "image"}
        for key in ("src", "href", "xlink:href", "poster", "background"):
            if key in values and (not image or self.bundle.include_images):
                values[key] = self.bundle.uri(values[key], self.owner, self.stack)
        if "srcset" in values and self.bundle.include_images:
            srcset = values["srcset"]
            for match in reversed(list(SRCSET_URL.finditer(srcset))):
                a, b = match.span(1)
                srcset = srcset[:a] + self.bundle.uri(match[1], self.owner, self.stack) + srcset[b:]
            values["srcset"] = srcset
        if values != dict(attrs):
            self.edits.append((start, end, self.tag(name, values, "/>" if original.endswith("/>") else ">")))

    def handle_startendtag(self, name, attrs):
        self.handle_starttag(name, attrs)

    def handle_endtag(self, name):
        start = self.position()
        if name == "script" and self.inline_script is not None:
            script_start, code = self.inline_script
            self.edits.append((script_start, self.raw.index(">", start) + 1, code))
            self.inline_script = None
        if name == "style" and self.inline_style is not None:
            css = self.bundle.css(self.raw[self.inline_style:start], self.owner, self.stack)
            self.edits.append((self.inline_style, start, css))
            self.inline_style = None
        if name == "body":
            self.body_end = start


def inkform_license(deck):
    shipped = (Path(__file__).resolve().parents[1] / "LICENSE").read_bytes()
    for directory in (deck, deck.parent, deck.parent.parent):
        path = directory / "LICENSE"
        if path.is_file():
            candidate = path.read_bytes()
            if candidate == shipped:
                return candidate.decode("utf-8")
    # A working deck may live in a project with a different license.
    return shipped.decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--no-images", action="store_true", help="保留相对图片路径的目录内调试模式")
    parser.add_argument("--out", default="index.single.html", type=Path)
    args = parser.parse_args()
    root = args.deck.expanduser().resolve()
    index = root / "index.html"
    out = (root / args.out.expanduser()).resolve()
    if out == index:
        parser.error("--out 不能覆盖源 index.html")
    try:
        _, problems = inspect(index)
        if problems:
            raise ValueError("\n".join(problems))
        bundle = Bundle(root, not args.no_images)
        result = bundle.markup(index, {index}, entry=True)
        katex = (root / "vendor/katex/LICENSE").read_text(encoding="utf-8").strip()
        project = inkform_license(root)
        licenses = ("\n  <!-- inkform MIT license included -->"
                    f'\n  <script type="text/plain" id="inkform-license">\n{project}</script>'
                    f"\n  <!-- KaTeX license\n{katex}\n-->")
        # Keep the charset declaration ahead of the license text.
        result, replaced = re.subn(r"<head\b[^>]*>(?:\s*<meta\s+charset\s*=[^>]*>)?",
                                   lambda m: m[0] + licenses, result, count=1, flags=re.I)
        if not replaced:
            raise ValueError("需要 <head> 保存 inkform 和 KaTeX 许可")
        with TemporaryDirectory(prefix=".inkform-bundle-", dir=out.parent) as work:
            temporary = Path(work) / out.name
            temporary.write_text(result, encoding="utf-8")
            temporary.replace(out)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"单文件已生成：{out}（{out.stat().st_size:,} 字节，含 inkform MIT 和 KaTeX 许可）")
    if args.no_images:
        print("目录内调试模式保留图片路径。")


if __name__ == "__main__":
    main()
