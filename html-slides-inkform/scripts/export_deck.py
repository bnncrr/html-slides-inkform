#!/usr/bin/env python3
"""Export and verify a 1280×720 deck. Playwright audits screen and print layouts."""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Keep CLI runs from leaving Python cache files beside the skill.
sys.dont_write_bytecode = True
from check_deck import inspect

VIEWPORT = {"width": 1280, "height": 720}
AUDIT_JS = r"""
async () => {
  const slides = [...document.querySelectorAll('.slide')];
  if (!matchMedia('print').matches) {
    const style = document.createElement('style');
    style.textContent = '.slide{visibility:visible!important}';
    document.head.append(style);
    window.__auditVisibility = style;
  }
  await document.fonts.ready;
  const images = [...document.querySelectorAll('img')];
  const imageFailures = (await Promise.all(images.map(async img => {
    try {
      img.loading = 'eager';
      await img.decode();
      if (img.naturalWidth <= 0) throw new Error('naturalWidth ≤ 0');
      return null;
    } catch (error) {
      return { src: (img.getAttribute('src') || img.getAttribute('srcset') || '').slice(0, 140),
        error: error.message };
    }
  }))).filter(Boolean);
  const out = {
    total: slides.length, seekMax: document.querySelector('#seek')?.max ?? null,
    mathDone: window.__mathDone === true, mathFail: window.__mathFail || null,
    katexErrors: document.querySelectorAll('.katex-error').length, math: [], leftover: [],
    chartsDone: window.__chartsDone === true,
    charts: document.querySelectorAll('figure.chart').length,
    chartSvgs: document.querySelectorAll('figure.chart > svg, figure.chart > * > svg').length,
    images: images.length, imageFailures, fontFailures: [], overflow: [], tiny: [],
    scaled: [], tooWide: [], pageNumbers: []
  };
  for (const font of document.fonts) if (font.status === 'error') out.fontFailures.push(font.family);
  const quant = n => Math.round(n * 100) / 100;
  const elementName = el => el.tagName.toLowerCase() +
    (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const localScale = el => {
    const transform = getComputedStyle(el).transform;
    return transform === 'none' ? 1 : Math.abs(new DOMMatrixReadOnly(transform).a);
  };
  const ignored = 'script,style,code,pre,textarea,noscript';
  const textRange = document.createRange();
  slides.forEach((slide, index) => {
    const page = index + 1;
    const slab = slide.getBoundingClientRect();
    const style = getComputedStyle(slide);
    const content = {
      left: slab.left + parseFloat(style.paddingLeft),
      top: slab.top + parseFloat(style.paddingTop),
      right: slab.right - parseFloat(style.paddingRight),
      bottom: slab.bottom - parseFloat(style.paddingBottom)
    };
    const number = slide.querySelector('.chrome .page-number');
    out.pageNumbers.push(number?.textContent.replace(/\s+/g, '') || null);
    out.math.push({
      inline: slide.querySelectorAll('.katex').length - slide.querySelectorAll('.katex-display').length,
      display: slide.querySelectorAll('.katex-display').length
    });
    if (slide.scrollWidth > slide.clientWidth + 1 || slide.scrollHeight > slide.clientHeight + 1) {
      out.overflow.push({page, node: '.slide scroll', scroll: [slide.scrollWidth, slide.scrollHeight]});
    }
    const clip = (rect, boundary, node) => {
      if (!(rect.width && rect.height)) return;
      const over = Math.max(boundary.left - rect.left, boundary.top - rect.top,
        rect.right - boundary.right, rect.bottom - boundary.bottom);
      if (over > 1.01) out.overflow.push({page, node, over: quant(over)});
    };
    slide.querySelectorAll('.math-block').forEach(block => {
      const wrapper = block.querySelector('.katex-display > .katex');
      const styleScale = localScale(block) * (wrapper ? localScale(wrapper) : 1);
      const recorded = Number(block.dataset.scaled ?? 1);
      const ratio = Math.min(styleScale, Number.isFinite(recorded) ? recorded : 1);
      if (ratio < 1) out.scaled.push({page, ratio});
      if (ratio < 0.85 || block.dataset.tooWide) out.tooWide.push({page, ratio});
      if (wrapper && block.dataset.scaled === undefined &&
          wrapper.getBoundingClientRect().width > block.getBoundingClientRect().width + 1.01) {
        out.overflow.push({page, node: 'unscaled .math-block'});
      }
      const body = wrapper?.querySelector(':scope > .katex-html');
      const tag = body?.querySelector(':scope > .tag');
      if (tag) {
        const rect = tag.getBoundingClientRect();
        clip(rect, block.getBoundingClientRect(), 'equation tag');
        for (const base of body.querySelectorAll(':scope > .base')) {
          const run = base.getBoundingClientRect();
          if (Math.min(rect.right, run.right) - Math.max(rect.left, run.left) > 1.01 &&
              Math.min(rect.bottom, run.bottom) - Math.max(rect.top, run.top) > 1.01) {
            out.overflow.push({page, node: 'equation tag', error: '编号与公式相撞'});
            break;
          }
        }
      }
    });
    [slide, ...slide.querySelectorAll('*')].forEach(el => {
      if (el.closest(ignored + ',.katex-html,.katex-mathml')) return;
      const computed = getComputedStyle(el);
      if (computed.visibility !== 'visible' || computed.display === 'none' || !el.getClientRects().length) return;
      const chrome = el.closest('.chrome');
      const sources = el.closest('.sources');
      const bounds = chrome || sources ? slab : content;
      const name = elementName(el);
      if (el !== slide) clip(el.getBoundingClientRect(), bounds, name);
      if (sources && el === sources && el.getBoundingClientRect().top < content.bottom - 1.01) {
        out.overflow.push({page, node: '.sources', error: '来源侵入内容区'});
      }
      if (sources && el === sources && el.getBoundingClientRect().bottom > slab.bottom - 26 + 1.01) {
        out.overflow.push({page, node: '.sources', error: '来源侵入进度线'});
      }
      for (const text of el.childNodes) {
        if (text.nodeType !== Node.TEXT_NODE || !text.data.trim()) continue;
        if (/\\[([]/.test(text.data)) out.leftover.push(page);
        if (!el.closest('.katex') && parseFloat(computed.fontSize) < 16) {
          out.tiny.push({page, node: name, size: computed.fontSize, text: text.data.trim().slice(0, 24)});
        }
        if (!el.closest('svg,.katex') && !el.matches('.deck-title')) {
          textRange.selectNodeContents(text);
          for (const rect of textRange.getClientRects()) clip(rect, bounds, name + ' text');
        }
      }
    });
  });
  window.__auditVisibility?.remove();
  delete window.__auditVisibility;
  return out;
}
"""


def find_chrome():
    for candidate in (os.environ.get("CHROME_BIN"), *(shutil.which(c) for c in ("google-chrome", "chromium", "chrome"))):
        if candidate and Path(candidate).is_file():
            return candidate
    for pattern in ("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome",
                    "~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"):
        hits = sorted(glob.glob(os.path.expanduser(pattern)))
        if hits:
            return hits[-1]
    return None


def launch(pw):
    chrome = find_chrome()
    return pw.chromium.launch(executable_path=chrome) if chrome else pw.chromium.launch()


def cold_context(browser, device_scale=1):
    context = browser.new_context(viewport=VIEWPORT, device_scale_factor=device_scale,
                                  reduced_motion="reduce", offline=True, service_workers="block")
    context.route(re.compile(r"^https?://"), lambda route: route.abort("internetdisconnected"))
    return context


def open_deck(context, index, start=1):
    page = context.new_page()
    messages = []
    page.on("pageerror", lambda error: messages.append(f"脚本错误：{error}"))
    page.on("requestfailed", lambda request: messages.append(f"资源请求失败：{request.url[:200]} ({request.failure})"))
    page.on("response", lambda response: messages.append(f"HTTP {response.status}：{response.url[:200]}")
            if response.status >= 400 else None)
    page.goto(f"{index.resolve().as_uri()}#{start}", wait_until="load")
    page.wait_for_function("window.__mathDone === true && window.__chartsDone === true", timeout=10000)
    return page, messages


def audit_page(page, source, messages, *, label="屏幕"):
    audit = page.evaluate(AUDIT_JS)
    total = len(source)
    expected = [{"inline": p["inline"], "display": p["display"]} for p in source]
    formats = [f"{i:02}/{total:02}" for i in range(1, total + 1)]
    errors = []
    if audit["total"] != total or audit["pageNumbers"] != formats:
        errors.append("页数或逐页页码不符")
    if audit["seekMax"] != str(total):
        errors.append(f"#seek.max={audit['seekMax']}，应为 {total}")
    if not audit["mathDone"] or audit["mathFail"] or audit["math"] != expected:
        errors.append(f"公式运行或逐页计数不符：{audit['mathFail'] or audit['math']}")
    if not audit["chartsDone"] or audit["charts"] != audit["chartSvgs"]:
        errors.append(f"图表只渲染 {audit['chartSvgs']}/{audit['charts']}")
    for key in ("katexErrors", "leftover", "imageFailures", "fontFailures", "overflow", "tiny", "tooWide"):
        if audit[key]:
            errors.append(f"{key}={audit[key]}")
    errors.extend(messages)
    if errors:
        raise ValueError(label + "审计失败\n" + "\n".join(errors))
    print(f"{label}审计通过：{total} 页，seek.max={audit['seekMax']}，"
          f"公式 {sum(p['inline'] + p['display'] for p in audit['math'])}，"
          f"图表 {audit['charts']}，图片解码 {audit['images']}/{audit['images']}，"
          "mathError=0、残留=0、溢出=0、小字=0、tooWide=0")
    return audit


def math_source(index):
    command = ["node", str(Path(__file__).with_name("validate_math.js")), "--json", str(index)]
    output = subprocess.run(command, capture_output=True, text=True)
    if output.returncode:
        raise ValueError(output.stderr.strip() or "公式预检失败")
    return json.loads(output.stdout)


def capture_pages(page, total, folder):
    paths = []
    for number in range(1, total + 1):
        page.evaluate("(n) => { location.hash = '#' + n; }", number)
        page.wait_for_function(
            "(n) => Array.from(document.querySelectorAll('.slide')).findIndex(x => x.classList.contains('active')) === n - 1",
            arg=number,
        )
        page.evaluate("() => Promise.all(document.getAnimations().map(a => a.finished.catch(() => {})))")
        path = folder / f"{number:02}.png"
        page.locator("#stage").screenshot(path=str(path), animations="disabled")
        paths.append(path)
    return paths


def playwright_export(index, source, outputs, work):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw, launch(pw) as browser:
        context = cold_context(browser)
        page, messages = open_deck(context, index, start=min(3, len(source)))
        audit_page(page, source, messages)
        if "vector" in outputs:
            page.emulate_media(media="print")
            page.evaluate("() => { if (window.__scaleMath) window.__scaleMath(); }")
            audit_page(page, source, messages, label="打印")
            page.pdf(path=str(outputs["vector"]), width="1280px", height="720px",
                     print_background=True, prefer_css_page_size=True, display_header_footer=False)
        context.close()
        if "raster" in outputs:
            import img2pdf
            raster = cold_context(browser, 2)
            page, messages = open_deck(raster, index)
            page.add_style_tag(content="#track{display:none!important}")
            audit_page(page, source, messages, label="截图")
            paths = capture_pages(page, len(source), work)
            dpi = img2pdf.get_fixed_dpi_layout_fun((192, 192))
            outputs["raster"].write_bytes(img2pdf.convert(*map(str, paths), layout_fun=dpi))
            raster.close()


def chrome_vector(index, out, chrome, work):
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-pdf-header-footer", "--disable-background-networking",
        "--virtual-time-budget=5000", "--window-size=1280,720",
        f"--user-data-dir={work / 'chrome-profile'}", f"--print-to-pdf={out}",
        index.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=45)


def verify_pdf(pdf, total, vector):
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", str(total), str(pdf)],
                          check=True, capture_output=True, text=True).stdout
    count = re.search(r"^Pages:\s+(\d+)", info, re.M)
    sizes = re.findall(r"^Page\s+\d+\s+size:\s+([\d.]+) x ([\d.]+) pts", info, re.M)
    if not count or int(count[1]) != total or len(sizes) != total or any(
            tuple(map(float, size)) != (960, 540) for size in sizes):
        raise ValueError(f"{pdf.name} 应为 {total} 页，每页 960×540 pt")
    if vector:
        result = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                                check=True, capture_output=True, text=True).stdout
        pages = result.split("\f")[:total]
        if len(pages) != total or any(not re.search(r"\w", re.sub(r"\d+\s*/\s*\d+", "", page)) for page in pages):
            raise ValueError(f"{pdf.name} 含无可提取正文的页")
    print(f"PDF 校验通过：{total} 页，每页 960×540 pt" + ("，每页有可提取文字" if vector else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--mode", choices=["vector", "raster", "both"], default="both")
    parser.add_argument("--engine", choices=["auto", "playwright", "chrome"], default="auto")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--verify", action="store_true", help="兼容旧用法，页数和尺寸总会校验")
    parser.add_argument("--skip-preflight", action="store_true", help="省略预检摘要，仍检查必须通过的资源和公式")
    args = parser.parse_args()
    index = args.deck.expanduser().resolve() / "index.html"
    out = args.out.expanduser().resolve() if args.out else index.with_suffix(".pdf")
    try:
        total, issues = inspect(index)
        if issues:
            raise ValueError("静态预检失败\n" + "\n".join(issues))
        source = math_source(index)
        if len(source) != total:
            raise ValueError("HTML 与公式扫描的页数不一致")
        if not args.skip_preflight:
            print(f"静态与公式预检通过：{total} 页")
        engine = args.engine
        if engine == "auto":
            try:
                import playwright
                engine = "playwright"
            except ImportError:
                engine = "chrome"
        if engine == "chrome" and args.mode == "raster":
            raise ValueError("Chrome 降级路径只支持矢量 PDF")
        if engine == "chrome" and not (chrome := find_chrome()):
            raise ValueError("找不到 Chromium，可用 CHROME_BIN 指定")
        final = {}
        if args.mode != "raster":
            final["vector"] = out
        if engine == "playwright" and args.mode != "vector":
            final["raster"] = out.with_name(out.stem + "-raster.pdf")
        with TemporaryDirectory(prefix=".inkform-export-", dir=out.parent) as tmp:
            work = Path(tmp)
            outputs = {kind: work / target.name for kind, target in final.items()}
            if engine == "playwright":
                playwright_export(index, source, outputs, work)
            else:
                print("Chrome 降级路径，仅导出矢量 PDF 并核对页数、尺寸及文字。")
                chrome_vector(index, outputs["vector"], chrome, work)
            for kind, result in outputs.items():
                verify_pdf(result, total, kind == "vector")
            for kind, result in outputs.items():
                result.replace(final[kind])
                print(f"{kind} PDF：{final[kind]}")
    except Exception as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
