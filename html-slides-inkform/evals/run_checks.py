#!/usr/bin/env python3
"""Offline smoke tests, boundary checks, and regression fixtures for the skill."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageChops, ImageOps
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
TEMPLATE = SKILL / "assets/template"
SCRIPTS = SKILL / "scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
from export_deck import audit_page, cold_context, launch, math_source, open_deck
from check_deck import WALL_IMAGES

CHECK = [sys.executable, str(SCRIPTS / "check_deck.py")]
EXPORT = [sys.executable, str(SCRIPTS / "export_deck.py")]
BUNDLE = [sys.executable, str(SCRIPTS / "bundle_single.py")]
VALIDATE = ["node", str(SCRIPTS / "validate_math.js")]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run(args, failure=None):
    cmd = list(map(str, args))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    output = result.stdout + result.stderr
    if failure is not None:
        require(result.returncode != 0 and failure in output, f"应失败并报告 {failure}\n{output}")
        return next(line for line in output.splitlines() if failure in line)
    require(result.returncode == 0, f"{' '.join(cmd)}\n{output}")
    return output.strip()


def copy_deck(target):
    shutil.copytree(TEMPLATE, target, ignore=shutil.ignore_patterns("*.pdf", "*.single.html"))
    return target / "index.html"


def go(page, number):
    page.evaluate("(n) => { location.hash = '#' + n; }", number)
    page.wait_for_function(
        """n => document.querySelectorAll('.slide')[n-1].matches('.active') &&
                  document.querySelectorAll('.slide.active').length === 1""",
        arg=number,
    )


def audit_offline(browser, index, *, walk=False, legacy=False, expected_fonts=20):
    context = cold_context(browser)
    page, messages = open_deck(context, index, start=3)
    source = math_source(index)
    total = len(source)
    font_total = page.evaluate("""async () => {
      const faces = Array.from(document.fonts);
      await Promise.all(faces.map(face => face.load()));
      return faces.length;
    }""")
    require(font_total == expected_fonts,
            f"{index.parent.name} 字体应加载完整，实际 {font_total}")
    data = audit_page(page, source, messages, label=f"离线 {index.parent.name}")
    require(page.locator(".slide.active .page-number").inner_text().replace(" ", "") == f"03/{total:02}",
            "#3 直达失败")
    if walk:
        for number in range(1, total + 1):
            go(page, number)
            target = page.locator(".slide.active")
            require(target.locator("h1").count() == 1 and target.is_visible(), f"第 {number} 页未显示")
            require(target.locator(".page-number").inner_text().replace(" ", "") == f"{number:02}/{total:02}",
                    f"第 {number} 页页码错误")
        page.keyboard.press("Home")
        require(page.evaluate("location.hash") == "#1", "Home 未回到第一页")
        page.keyboard.press("ArrowRight")
        require(page.evaluate("location.hash") == "#2", "方向键未翻页")
        page.keyboard.press("End")
        require(page.evaluate("location.hash") == f"#{total}", "End 未到末页")
        seek = page.locator("#seek").bounding_box()
        page.mouse.click(seek["x"] + seek["width"] * 0.5, seek["y"] + seek["height"] * 0.5)
        selected = page.locator("#seek").input_value()
        require(int(selected) in {(total + 1) // 2, total // 2 + 1}, "点击进度线未跳到居中页")
        require(page.evaluate("location.hash") == "#" + selected, "进度线值与当前页失配")
        require(page.locator("figure.chart svg rect").count() == 2, "柱图未绘制两列")
    if legacy:
        page.emulate_media(media="print")
        if not page.locator("#chrome").count():
            page.evaluate("window.__scaleMath()")
        audit_page(page, source, messages, label=f"打印 {index.parent.name}")
        if page.locator("#chrome").count():
            require(page.locator("#chrome").is_hidden(), "单例 chrome 未隐藏")
            require(page.locator(".chrome .deck-title").first.inner_text() == "旧版单例版式", "单例题名复制错误")
    require(not messages, messages)
    context.close()
    return data


def change(text, old, new):
    require(old in text, f"故障注入找不到 {old[:80]}")
    return text.replace(old, new, 1)


def check_faults(work, index):
    original = index.read_text(encoding="utf-8")
    output = work / "expected-failure.pdf"
    export = lambda: [*EXPORT, index.parent, "--engine", "playwright", "--mode", "vector", "--out", output]

    def fail(args, expected, label):
        detail = run(args, failure=expected)
        require(not output.exists(), "验收失败却写出了 PDF")
        print(f"故障注入 {label}：按预期失败（{detail}）")

    images = index.parent / "assets"
    webp = images / "style-person.webp"
    for path in (webp, index.parent / "vendor/katex/fonts/KaTeX_AMS-Regular.woff2"):
        data = path.read_bytes()
        path.unlink()
        fail(export(), path.name, "删除 " + path.name)
        path.write_bytes(data)

    # A nonempty invalid WebP passes resource preflight and must fail in decode().
    data = webp.read_bytes()
    webp.write_bytes(b"")
    fail([*CHECK, index], "零字节", "空 WebP")
    webp.write_bytes(b"invalid nonempty WebP")
    fail(export(), "imageFailures", "非空损坏 WebP")
    webp.write_bytes(data)

    without_seek = re.sub(r'<input id="seek"[^>]*>', '', original, count=1)
    index.write_text(without_seek, encoding="utf-8")
    fail(export(), "#seek.max=None", "缺进度控件")
    index.write_text(original, encoding="utf-8")
    runtime = images / "deck.js"
    program = runtime.read_text(encoding="utf-8")
    runtime.write_text(change(program, "seek.max = total;", "seek.max = total - 1;"), encoding="utf-8")
    fail(export(), "#seek.max=27", "错误进度上限")
    runtime.write_text(program, encoding="utf-8")

    no_katex = re.sub(r'<(?:script defer src|link rel="stylesheet" href)="vendor/katex/[^"]+"[^>]*>(?:</script>)?',
                     "", original)
    index.write_text(no_katex, encoding="utf-8")
    fail(export(), "缺本地 KaTeX", "公式页无 KaTeX")

    index.write_text(change(original, ' data-deck="inkform-specimen"', ''), encoding="utf-8")
    fail([*CHECK, index], 'data-specimen="wall"', "普通稿插入样张墙")
    fewer_figures = re.sub(r'<figure><img src="assets/style-quad-2.webp".*?</figure>', '', original, count=1)
    index.write_text(fewer_figures, encoding="utf-8")
    fail([*CHECK, index], '第 12 页 s-triptych 需 3 幅', "三联缺一幅")

    network_img = change(original, "assets/style-person.webp", "https://example.com/person.webp")
    index.write_text(network_img, encoding="utf-8")
    fail([*CHECK, "--legacy", index], "禁止绝对路径或远程依赖", "远程图片不属于引文链接")

    for invalid in (r"\(a < b\)", r"\[\begin{aligned}a&=b\end{aligned}\]",
                    r"\(a <b>b</b>\)", r"\(a+b", "$a+b$", r"\(\unknown{a}\)"):
        index.write_text(change(original, r"\(a\)", invalid), encoding="utf-8")
        fail([*VALIDATE, index], '第 4 页', invalid)
    valid = change(original, r"\(a\)", r"\(\text{左段}:a &lt; b\)")
    valid = change(valid, r"\[x=a+b\tag{1}\]", r"\[\begin{aligned}a&amp;=b\end{aligned}\tag{1}\]")
    index.write_text(valid, encoding="utf-8")
    run([*VALIDATE, index])
    print("公式实体正例：中文在 \\text{}，&lt; 与 &amp; 均严格解析通过")
    index.write_text(original, encoding="utf-8")


def minimum_white_assets(deck):
    for filename in WALL_IMAGES:
        path = deck / "assets" / filename
        with Image.open(path) as original:
            gray = original.convert("L")
        box = ImageChops.invert(gray).getbbox()
        fitted = ImageOps.contain(gray.crop(box), (1488, 788), Image.Resampling.LANCZOS)
        canvas = Image.new("L", (1600, 900), 255)
        canvas.paste(fitted, ((1600 - fitted.width) // 2, (900 - fitted.height) // 2))
        canvas.save(path, "WEBP", lossless=True)


def press_layouts(browser, index, work, evidence=None):
    original = index.read_text(encoding="utf-8")
    # Use a real near-500px equation and an exact 500px containing measure,
    # so the width ratio can be tested without rounding from font metrics.
    long_math = r"\[x=a+b+\underbrace{c_1+c_2+c_3+c_4+c_5}_{\text{示例附加项}}\tag{3}\]"
    stressed = change(original, r"\[x=a+b\]", long_math)
    stressed = change(stressed, "<figcaption>占位几何</figcaption>",
                      "<figcaption>占位几何 · 两段共用的接点与全长标记</figcaption>")
    for caption in ("合上", "半开", "打开", "抽出纸页"):
        old = f'<figcaption>{caption}</figcaption>'
        location = stressed.index('<section class="slide s-quad"')
        stressed = stressed[:location] + change(stressed[location:], old,
            f'<figcaption>{caption}<br>同一画面提供一个观察位置</figcaption>')
    narrow = """<style>
    #slide-09 .math-block {width:424.5px}
    #slide-09 .math-block .katex-html {width:500px}
    #slide-09 .illustrated img {height:320px}
    </style>"""
    stressed = change(stressed, "</head>", narrow + "\n</head>")
    index.write_text(stressed, encoding="utf-8")
    bad_pdf = work / "width-rejected.pdf"
    detail = run([*EXPORT, index.parent, "--engine", "playwright", "--mode", "vector", "--out", bad_pdf],
                 failure="tooWide=[{'page': 9, 'ratio': 0.849")
    require(not bad_pdf.exists(), "0.849 失败稿生成了 PDF")
    print("公式下界反例：" + detail)
    index.write_text(change(stressed, "width:424.5px", "width:425px"), encoding="utf-8")

    context = cold_context(browser)
    page, messages = open_deck(context, index, start=9)
    source = math_source(index)
    audit = audit_page(page, source, messages, label="第 9／13 页压测")
    require(any(x["page"] == 9 and abs(x["ratio"] - 0.850) < 1e-6 for x in audit["scaled"]),
            "第 9 页没有达到精确的 0.850")
    data = page.evaluate("""() => {
      const box = el => el.getBoundingClientRect();
      const delta = (parent, child) => Math.min(box(child).left - box(parent).left,
        box(parent).right - box(child).right);
      const part = document.querySelector('#slide-09 .math-block');
      const formula = part.querySelector('.katex-html');
      const tag = formula.querySelector('.tag');
      const figures = [...document.querySelectorAll('#slide-13 figure')];
      const formulaEnd = Math.max(...[...formula.querySelectorAll(':scope > .base')].map(el => box(el).right));
      return {tagClearance: box(tag).left - formulaEnd, tagInset: delta(part, tag), formulaWidth: formula.getBoundingClientRect().width,
        imageHeight: box(document.querySelector('#slide-09 img')).height,
        captions: figures.map(el => {
          const img = el.querySelector('img'), cap = el.querySelector('figcaption');
          const rows = new Set();
          for (const child of cap.childNodes) {
            if (child.nodeType !== Node.TEXT_NODE || !child.data.trim()) continue;
            const range = document.createRange();
            range.selectNodeContents(child);
            for (const rect of range.getClientRects()) rows.add(rect.top);
          }
          return {gap: box(cap).top - box(img).bottom, rows: rows.size,
                  imageInset: delta(el, img), height: box(cap).height};
        })};
    }""")
    require(data["imageHeight"] == 320 and data["tagInset"] >= -1 and data["tagClearance"] >= 12 and abs(data["formulaWidth"] - 425) < 0.1,
            f"桥页图、宽度或编号越界：{data}")
    require(all(c["gap"] >= 0 and c["rows"] == 2 and c["imageInset"] >= -1 for c in data["captions"]),
            f"四格图和两行图注失配：{data}")
    if evidence:
        page.screenshot(path=str(evidence / "stress-09.png"), animations="disabled")
        go(page, 13)
        page.screenshot(path=str(evidence / "stress-13.png"), animations="disabled")
    page.emulate_media(media="print")
    page.evaluate("window.__scaleMath()")
    print_audit = audit_page(page, source, messages, label="第 9／13 页打印压测")
    require(print_audit["scaled"] == audit["scaled"], "打印缩放比例与屏幕不同")
    print(f"第 9 页 ratio=0.850，图高 {data['imageHeight']:.0f}px，公式编号离左栏边界至少 "
          f"{max(0, data['tagInset']):.2f}px，与公式正文间距 {data['tagClearance']:.2f}px")
    print("第 13 页图注两行×4，图注与图框的间隔为 " +
          " / ".join(f"{c['gap']:.0f}" for c in data["captions"]) + "px")
    context.close()

    minimum_white_assets(index.parent)
    context = cold_context(browser)
    page, messages = open_deck(context, index, start=17)
    audit_page(page, source, messages, label="第 17 页紧白边压测")
    page.set_viewport_size({"width": 640, "height": 360})
    page.wait_for_function("document.querySelector('#stage').getBoundingClientRect().width === 640")
    wall = page.evaluate("""() => {
      const labels = [...document.querySelectorAll('#slide-17 figcaption')];
      const last = Math.max(...labels.map(el => el.getBoundingClientRect().bottom));
      const footer = document.querySelector('#slide-17 .specimen-caption').getBoundingClientRect();
      const track = document.querySelector('#track').getBoundingClientRect();
      return {labels: labels.map(el => el.textContent), rowGap: footer.top - last,
              footerGap: track.top - footer.bottom, rowHeight: labels[0].getBoundingClientRect().height};
    }""")
    require(wall["labels"] == ["人物", "场景", "关系", "物件", "双联", "四格"] and
            wall["rowGap"] >= 1 and wall["footerGap"] >= 1 and wall["rowHeight"] >= 8 and not messages,
            f"墙面标签或页脚越界：{wall}")
    if evidence:
        page.screenshot(path=str(evidence / "stress-17-640.png"), animations="disabled")
    print(f"第 17 页 640×360：六个标签，标签高 {wall['rowHeight']:.2f}px，"
          f"第二行到总图注 {wall['rowGap']:.2f}px，总图注到进度线 {wall['footerGap']:.2f}px")
    context.close()


def main():
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    require(len(cases) >= 4 and all(c.get("input") and c.get("expect") and c.get("fail_if") for c in cases),
            "case 应包括输入、期望和失败条件")
    with TemporaryDirectory(prefix=".inkform-evals-", dir=HERE) as folder:
        work = Path(folder)
        index = copy_deck(work / "无网络 展示目录")
        run([*CHECK, index])
        single = work / "只有一个 文件"
        single.mkdir()
        standalone = single / "墨与式 单文件.html"
        run([*BUNDLE, index.parent, "--out", standalone])
        run([*CHECK, standalone])
        require(len(list(single.iterdir())) == 1, "单文件目录不得依赖兄弟文件")
        check_faults(work, index)
        with sync_playwright() as pw, launch(pw) as browser:
            audit_offline(browser, index, walk=True)
            audit_offline(browser, standalone, walk=True)
            for filename, kind, total in (("legacy-a.html", "A", 3), ("legacy-b.html", "B", 5)):
                copy = copy_deck(work / f"旧版 {kind}")
                shutil.copyfile(HERE / "fixtures" / filename, copy)
                if kind == "B":
                    shutil.rmtree(copy.parent / "vendor")
                    (copy.parent / "print.css").unlink()
                    run([*CHECK, copy], failure="缺 print.css")
                summary = run([*CHECK, "--legacy", copy])
                require(f"{total} 页" in summary, summary)
                audit_offline(browser, copy, legacy=True, expected_fonts=0 if kind == "B" else 20)
            press_layouts(browser, copy_deck(work / "三页 压测"), work)
    print("离线验收通过：目录及单文件、两份旧稿夹具、资源故障、公式下界和三页压测")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
