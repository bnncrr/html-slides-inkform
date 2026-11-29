# 离线目录、矢量 PDF 与单文件

使用项目内 Python。Playwright 验收需要可运行的 Chromium 和 Poppler。严格校验用 Node。Pillow 用于样图和回归，img2pdf 用于可选截图 PDF。

## 目录验收

在项目根目录执行下面的命令。换稿时将示例中的模板目录替换为自己的演示目录。

```bash
.venv/bin/python html-slides-inkform/scripts/check_deck.py html-slides-inkform/assets/template/index.html
node html-slides-inkform/scripts/validate_math.js html-slides-inkform/assets/template/index.html
.venv/bin/python html-slides-inkform/scripts/export_deck.py html-slides-inkform/assets/template \
  --engine playwright --mode vector
pdfinfo html-slides-inkform/assets/template/index.pdf
pdftotext -f 5 -l 5 -layout html-slides-inkform/assets/template/index.pdf -
pdffonts -f 5 -l 9 html-slides-inkform/assets/template/index.pdf
```

Playwright 从非首页进入，在冷浏览器里先审屏幕，再审打印媒介，最后写入 PDF。屏幕与打印均要通过字体、图像、图表、公式、页码和版面检查。逐页核对 960×540pt 和可提取文字。任何必检失败都不会替换已有输出。

`--mode raster` 输出 2× 截图 PDF，`--mode both` 同时输出两种。`--out` 指定矢量路径，截图稿在同一目录加 `-raster.pdf`。Chromium 可用 `CHROME_BIN` 指定，`--engine auto` 优先选择 Playwright。`--verify` 兼容既有用法，尺寸与页数始终核验。`--skip-preflight` 只省略预检摘要，必检资源与公式仍须通过。

Chrome 是降级路径。`--engine chrome --mode vector` 只用已有浏览器输出矢量 PDF 并核对页数、尺寸和文字。发布验收使用 Playwright。

## 单文件

```bash
.venv/bin/python html-slides-inkform/scripts/bundle_single.py html-slides-inkform/assets/template
```

`index.single.html` 内联本地 CSS、经典 JS、KaTeX 许可、WOFF2 和图像。需要目录内调试时可用 `--no-images` 保持相对图片路径。独立分发时把单文件复制进空目录，断网复看公式、图表和选页。

单文件打包支持经典顺序脚本和基本 `@import`，包含条件媒体查询。带 `layer`／`supports` 的 CSS 导入或模块／异步外部脚本会报错，需先合并成静态资源。外部引文链接属于用户主动访问，离线播放时资源请求不依赖这些链接。

## 同步和回归

先改 `assets/` 的公用源或 `vendor/katex/` 的唯一源，再同步模板副本。哈希检查包含 KaTeX 字体与许可。

```bash
.venv/bin/python html-slides-inkform/scripts/sync_runtime.py
.venv/bin/python html-slides-inkform/scripts/sync_runtime.py --check
.venv/bin/python html-slides-inkform/evals/run_checks.py
```

回归把目录及单文件放入隔离的中文空格路径。对资源故障、公式缩放下界和旧版结构执行独立检查。拷贝整个目录或交付单文件，附上通过验收的矢量 PDF。
