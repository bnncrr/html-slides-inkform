# inkform · 墨与式

一套黑白极简的 HTML 幻灯片系统。先看画：场景图用粗线、大形和一条支撑线画出动作与空间。再看公式：本地 KaTeX，行间式 54px。28 页版式标本，22 页说明书。

28 页版式标本 · 22 页说明书 · MIT

[28 页版式标本 PDF](html-slides-inkform/assets/template/index.pdf) · [22 页说明书 PDF](showcase/index.pdf) · [离线单文件](showcase/index.single.html)

![一个关系：两个人、一张纸、一条桌边](docs/scenes/discuss.png)

## 先看画

每张图先写一句动作：谁在做什么、动哪件东西、其他人看哪里。2–4 人，一个主动作，一条地面/桌面/墙面线；人物不画五官，手只交代接触。1600×900 主线 8–9px，每件物体最多 3 个识别细节；缩到 320px，仍能读出主体和动作。需要时，屏幕和纸面加一组示意线条，读者知道上面有内容，不会读到假字。

图的线宽、留白、黑白和标题、图注、页码共用一套刻度。一页里先看到动作，再读到字。

![同一场景，只改屏幕内容](docs/scenes/talk-pair.png)

![第 17 页 · 六种使用时刻](docs/showcase/page-17.png)

## 再看公式

![28 页标本 · 第 5 页，Σ 推导](docs/template/page-05.png)

行间式 54px，本地 KaTeX，Σ、万有引力、推导链都能排。公式在 PDF 里是可选文本，320px 和打印都清楚。`s-math-sketch` 桥页把式子和画面放在同一页：左边式子，右边图，一页解释一个关系。

![28 页标本 · 第 6 页，万有引力](docs/template/page-06.png)

![28 页标本 · 第 9 页，公式与图示](docs/template/page-09.png)

## 其余

![第 20 页 · 28 页标本](docs/showcase/page-20.png)

27 种页型，28 页标本；离线放映；矢量 PDF；单文件；检查脚本；旧稿兼容。它们放在最后。

## 完整说明书

本地双击 `showcase/index.html` 可翻阅交互版；下面是 22 页逐页图片。

<details>
<summary>22 页逐页图片（点击展开）</summary>

![第 01 页 · inkform · 墨与式](docs/showcase/page-01.png)

![第 02 页 · 它是一条从讲稿到 PDF 的流水线。](docs/showcase/page-02.png)

![第 03 页 · 文字、图表和插图常常各说各的。](docs/showcase/page-03.png)

![第 04 页 · 把公式和简笔画分成两种语域。](docs/showcase/page-04.png)

![第 05 页 · 一页靠什么成立，就用哪种语域。](docs/showcase/page-05.png)

![第 06 页 · 判定只看三件事：D、I、N。](docs/showcase/page-06.png)

![第 07 页 · 先把符号的对象、单位、范围写清。](docs/showcase/page-07.png)

![第 08 页 · 先算总时长，再定页数上限。](docs/showcase/page-08.png)

![第 09 页 · 推导页的承重公式不超过四个。](docs/showcase/page-09.png)

![第 10 页 · 一幅图只承担一个关系。](docs/showcase/page-10.png)

![第 11 页 · 同一对象，只改一个条件。](docs/showcase/page-11.png)

![第 12 页 · 四个画面共同支撑一个判断。](docs/showcase/page-12.png)

![第 13 页 · 一个数字要带单位、分母和基准。](docs/showcase/page-13.png)

![第 14 页 · 调用什么：六个脚本，加一个回归检查。](docs/showcase/page-14.png)

![第 15 页 · 四步：计划、制作、验收、交付。](docs/showcase/page-15.png)

![第 16 页 · 交付物是一套可验收的包。](docs/showcase/page-16.png)

![第 17 页 · 同一套页型，服务的六种使用时刻。](docs/showcase/page-17.png)

![第 18 页 · 它不做什么，和它做什么一样重要。](docs/showcase/page-18.png)

![第 19 页 · 复制一个目录，从一页判断开始。](docs/showcase/page-19.png)

![第 20 页 · 28 页标本，覆盖 27 种页型。](docs/showcase/page-20.png)

![第 21 页 · 许可干净，才能真的带走。](docs/showcase/page-21.png)

![第 22 页 · 先写清这一页要让观众带走什么。](docs/showcase/page-22.png)

</details>

## 怎么用

1. 把 `html-slides-inkform/` 复制到项目的 `.agents/skills/`。
2. 把 `html-slides-inkform/assets/template/` 复制到工作目录（例如 `slides/`），编辑 `slides/index.html`；把逐页页码和 `#seek` 改成实际页数。
3. 在项目根目录准备环境，运行检查、公式校验和导出。

还需要 Node.js（`node`）和 Poppler（`pdfinfo`、`pdftotext`）。

```bash
uv venv .venv
uv pip install --python .venv/bin/python playwright img2pdf python-pptx
.venv/bin/python -m playwright install chromium

.venv/bin/python .agents/skills/html-slides-inkform/scripts/check_deck.py slides/index.html
node .agents/skills/html-slides-inkform/scripts/validate_math.js slides/index.html
.venv/bin/python .agents/skills/html-slides-inkform/scripts/export_deck.py slides --engine playwright --mode vector
```

需要单文件时运行 `bundle_single.py slides`。完整规则见 [SKILL.md](html-slides-inkform/SKILL.md)。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `html-slides-inkform/SKILL.md` | 语域判定、制作流程和交付门槛 |
| `html-slides-inkform/assets/template/` | 28 页版式标本与可复制骨架 |
| `html-slides-inkform/assets/`、`html-slides-inkform/vendor/katex/` | 公共运行时源文件与本地 KaTeX |
| `html-slides-inkform/references/` | 6 份制作与验收参考 |
| `html-slides-inkform/scripts/`、`html-slides-inkform/evals/` | 制作工具和回归检查 |
| `showcase/` | 22 页说明书、PDF 和单文件 |
| `docs/showcase/` | README 里的 22 页说明书图片 |
| `docs/scenes/`、`docs/template/` | 首屏的场景图和公式页样张 |

## 许可

代码、模板和文档使用 MIT 许可。KaTeX 及其 20 个 WOFF2 字体随附原 MIT 许可；示例场景插图由 Codex 生成，用于非纪实示意。 [MIT 许可](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md)

## English

Inkform is a black-and-white HTML slide system for talks that need rigorous formulas and clear line-drawing scenes. It includes a 28-page specimen and a 22-page manual; the manual is shown above page by page. Local KaTeX, offline playback, vector PDF and single-file HTML. [Specimen PDF](html-slides-inkform/assets/template/index.pdf) · [Manual PDF](showcase/index.pdf) · [License](LICENSE).
