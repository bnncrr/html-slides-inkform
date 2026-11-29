# 公式接入与验收

## 本地接入

保留 `vendor/katex/` 的 KaTeX、MIT 许可与 20 个 WOFF2。下列资源必须随目录。脚本用 `defer` 并保持顺序。单文件由打包器内联 CSS、JS、字体与 KaTeX 许可。

```html
<link rel="stylesheet" href="vendor/katex/katex.min.css">
<link rel="stylesheet" href="assets/deck.css">
<link rel="stylesheet" href="print.css" media="print">
<script defer src="vendor/katex/katex.min.js"></script>
<script defer src="vendor/katex/contrib/auto-render.min.js"></script>
<script defer src="assets/charts.js"></script>
<script defer src="assets/deck.js"></script>
```

## 源串写法

行内式用 `\(...\)`，行间式用 `\[...\]`。中文放在 `\text{}` 中，HTML 源里的 `<` 和 `&` 分别写 `&lt;`、`&amp;`。每段公式在一个连续的文本节点，定界符和内容之间允许换行。代码片段用 `pre` 或 `code`。

```html
<p>设 \(a &lt; b\)，其中 \(b_{\text{右段}}\) 表示右段。</p>
<div class="math-block">
  \[\begin{aligned}
  x &amp;= a+b\\
  b &amp;= x-a
  \end{aligned}\tag{1}\]
</div>
```

- 符号表交代对象、单位、取值范围和后续使用位置。推导步骤用 `\tag{}` 编号并写理由。命题依次呈现条件、命题式、证明直觉。
- 公式过宽时先缩短下标、删去页内重复定义，再考虑断行或拆页。桥页始终只有一条单行行间式和一幅图。
- `.math-block` 留至少 24px 的正文间距。运行时等字体就绪后测量含编号在内的实际宽度，记录未舍入的比例。比值恰好 0.85 可通过，小于 0.85 即失败。

## 可复核的断言

1. `validate_math.js` 按页报告行内和行间数。KaTeX 参数为 `throwOnError: true`、`strict: 'error'`、`trust: false`。错命令、跨标签、漏定界符、正文美元定界符与裸小于号或 ampersand 都带页码和行号失败。
2. 浏览器每页实际公式数必须等于源串数，同时检查 `__mathDone`、`__mathFail`、`.katex-error` 与残留定界符。无公式的页稿也完成就绪状态。有公式时必须加载本地 KaTeX。
3. 在屏幕和打印媒介下比对宽度、编号位置及脚注。抽查公式页的 `pdftotext -layout` 输出以及 `pdffonts` 的 KaTeX 字体嵌入。

常见修复包括给 `\text{}` 补括号，把 `&` 改为 `&amp;`，以及把分落在 HTML 标签两侧的公式合成一个文本节点。若开头和结尾看似成对但出现红字，逐条运行严格解析并检查该页的渲染计数。
