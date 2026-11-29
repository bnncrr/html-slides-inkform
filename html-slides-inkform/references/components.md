# 页型合同

每页用 `section.slide` 作根并包含一个 `h1`。标题预算以去空白后的可见字符数计，行数以 1280×720 的成页渲染为准。普通标题最多两行，正文常规 28px、下限 24px。图注 17px，每幅图有描述性 `alt`。来源 16px，至多三行。普通图注用一行，原图可用两行。

## 用途、预算与禁用条件

| class 或原生标签 | 语域 | 用途 | h1 字数 | 正文／图注预算 | 何时禁用或改版 |
|---|---|---|---:|---|---|
| `s-title` | 共享 | 封面 | ≤26，≤3 行 | 副题 ≤2 行，署名或引文 ≤1 行 | 内页论证。多行机构或署名条 |
| `s-agenda` | 共享 | 路线 | ≤20 | 3–5 项，各 ≤22 字、1 行 | 讲述只有一个问题且可直接开讲 |
| `s-turn` | 共享 | 转折 | ≤20 | 只放 h1 | 本页还需展开证据或解释 |
| `s-quote` | 共享 | 核心句或引文 | ≤42，≤2 行 | 原话出处 1 行。全稿 ≤2 页 | 普通过场。原话无法定位 |
| `slide` | 共享 | 纯文、长文拆页 | ≤28 | 导语 ≤28 字，2–3 段，各 ≤2 行，合计 ≤110 字 | 本页任务是逐项比较数值或推导 |
| `s-list` | 共享 | 有顺序或共同维度的要点 | ≤28 | 3–4 条，项名 ≤10 字、解释 ≤24 字 | 需要显示先后状态时用 `s-seq` |
| `compare` | 共享 | 同口径双栏对照 | ≤28 | 每侧标题 ≤10 字，正文 ≤48 字、≤2 句 | 两侧问题或分母不一致 |
| `s-cards` | 共享，少用 | 三个真正并列的对象 | ≤28 | 恰好三项，每项标题 ≤8 字、正文 ≤2 行 | 有时间顺序、能用数据表直接比较，或有图能解释差别时禁用 |
| `s-seq` | 共享，少用 | 2–4 个真实步骤 | ≤28 | 每步一个动作短标题、解释 ≤24 字 | 并列概念、只有抽象标签、箱箭流程图均禁用 |
| `evidence` | 共享 | 一个关键数字 | ≤28 | 单位、分母、基准齐全，≤2 句解读 | 两个以上数字同等重要时用 `table` |
| `table` | 共享 | 精确比较和复核 | ≤28 | 2–5 行、≤4 列、每格 ≤2 行 | 分母不可比、需要缩字或加入竖线时拆页 |
| `chart` | 共享 | 一张可复算的统计图 | ≤28 | 折线 ≤2 系列，柱 ≤6 分类，环形 ≤5 部分。图注 ≤2 行 | 数字无来源，或读者只需核对少数精确值 |
| `figure-wide` | 共享 | 原图或真实几何标本 | ≤28 | 一图，图高 ≤452px，图注 ≤2 行 | 无来源的课题图。灰色假图。展示机制的场景插图用 `s-wide` |
| `s-end` | 共享 | 收束 | ≤32，≤2 行 | 至多一行结语或可点击来源 | 末页首次引入证据、符号或新论点 |
| `illustrated` | S | 单图加短句 | ≤28 | 1 图，≤391px。两句共 ≤52 字，1 行图注 | 图可删而论证关系完全不变 |
| `s-diptych` | S | 双联显示一个条件差异。模板用屏幕无内容／有内容作同机位对照 | ≤28 | 两个独立 `figure` 或一幅复合图，每幅画面的标签 ≤18 字 | 两幅尺度、观察对象或比较维度失配 |
| `s-triptych` | S | 三种观察或三个证据入口 | ≤28 | 3 幅画面，每幅标签 ≤14 字，总说明 ≤22 字。标本墙特例为 6 幅，标签为「样张一」至「样张六」，组注为「风格样张」 | 只有重复构图而第三幅没有独立观察。墙变体禁用于普通内容 |
| `s-quad` | S | 四个独立观察或四个使用时刻共同支撑一个判断 | ≤28 | 4 幅，各 ≤24 字、2 行。标本四格用单行图注 | 2×2 分类矩阵，或没有四个独立观察或使用时刻 |
| `s-compare-art` | S | 先读两个条件，再用图定位差别 | ≤28 | 两侧标题各 ≤10 字、正文各 ≤30 字，配一幅宽图或同尺度两幅 | 只需两行图注即可完成比较时用 `s-diptych` |
| `s-timeline` | S | 同一对象的先后变化，模板用「备」的稿纸排序动作 | ≤28 | 1 图，2–3 个实有时间点，各说明 ≤20 字 | 日期只是装饰。事件并无共同对象或先后关系 |
| `s-wide` | S | 全幅场景呈现空间关系，如讲、贴、评 | ≤28 | 1 图高 ≤452px，图注 ≤2 行、≤40 字 | 图的阅读依赖长段说明，或图本身是需准确引用的原图 |
| `s-setup` | M | 符号和假设 | ≤28 | 新符号一般 ≤3、专业设定页 ≤6，假设 ≤3 条，各 ≤2 行 | 符号无对象、单位或范围说明 |
| `s-derive` | M | 逐步推导 | ≤28 | 54px 行间式逐步编号，通常 2 式。26px 理由各 ≤26 字，式与理由间距 28px。3–4 式仅在实测放得下时使用 | 任一步省略后改变结论。或超过 4 行 |
| `s-prop` | M | 一个命题 | ≤28 | 至多 1 个 54px 行间式。条件 28px、直觉 26px，各 ≤2 行 | 多命题同页。整段证明 |
| `s-assumption` | M | 假设开关 | ≤28 | 3 列、1–3 行。条件、生效处、撤销后果各 ≤2 行 | 只有提醒，没有可指认的步骤和后果 |
| `s-lit` | M | 文献或方法定位 | ≤28 | 3 行，来源、做法、增量每格 ≤2 行 | 只有文献名单，或来源定位不可核对 |
| `s-math-sketch` | 跨语域 | 对照一个式子和一个画面 | ≤28 | 1 个单行行间式，解释 ≤2 行，单图 ≤320px，图注 ≤1 行 | 一图对应不了变量、需多步推导，或所需缩放低于 0.85 |

## 通用页眉和图组

把下列页眉放在每一页。封面隐藏题名，保留右上页码。可选来源区见设计系统。 [design-system](design-system.md)

```html
<header class="chrome">
  <span class="deck-title">演示题名</span>
  <span class="page-number"><b>01</b> / <span class="tot">08</span></span>
</header>
```

下面的 27 个骨架省略重复页眉。共享组件保留在内部节点，表格兼容 `<table>` 和 `.research-comparison`。旧 `.sequence`、`.s-key`、`.has-compare-art/.compare-art`、`.has-wide-art/.evidence-preview` 和 `.everyday-grid` 可沿用。三联例外 `data-specimen="wall"` 为标本第 17 页所用，包含六个 `figure` 和组注。

场景用 16:9。单人 16:9 时主体要占画宽 55–80%，避免两侧大片空白。需要时用 4:3 裁切。

场景图先写动作句，优先 2–4 人、一个主动作、一条支撑线。密度与伪内容见 [sketch.md](sketch.md)。

双联、三联及四格优先用独立 `figure`。模板第 11 页示范两个独立 `figure` 的双联，第 12、13 页也使用独立 `figure`。复合母图仍可用 `data-panels="2"`，三联或四格相应使用 `"3"` 或 `"4"`，均声明在唯一的 `figure` 上。图注和 `alt` 按阅读顺序说明每幅。复合图用 `object-fit:contain` 并审查中缝与外沿。

```html
<!-- 共享 14 种 -->
<section class="slide s-title"><h1>主标题</h1><p class="subtitle">副题</p></section>
<section class="slide s-agenda"><h1>路线</h1><ol><li>问题一</li><li>问题二</li><li>问题三</li></ol></section>
<section class="slide s-turn"><h1>一句转折</h1></section>
<section class="slide s-quote"><h1>一句引文</h1><p class="attribution">可核对的出处</p></section>
<section class="slide"><h1>判断</h1><p class="lead">导语</p><div class="body-copy"><p>依据</p><p>范围</p></div></section>
<section class="slide"><h1>要点</h1><ul class="s-list"><li><span class="term">项名</span><span class="desc">解释</span></li></ul></section>
<section class="slide"><h1>比较</h1><div class="compare"><article><h2>甲</h2><p>同口径信息</p></article><article><h2>乙</h2><p>同口径信息</p></article></div></section>
<section class="slide"><h1>三个并列项</h1><div class="s-cards"><article><h2>甲</h2><p>说明</p></article><article><h2>乙</h2><p>说明</p></article><article><h2>丙</h2><p>说明</p></article></div></section>
<section class="slide"><h1>先后步骤</h1><div class="s-seq"><div class="step"><h2>第一步</h2><p>动作</p></div><div class="step"><h2>第二步</h2><p>动作</p></div></div></section>
<section class="slide"><h1>关键数字</h1><div class="evidence"><div><p class="measure"><strong>2</strong><span>个</span></p><p class="measure-note">分母</p></div><div class="detail"><p>比较基准和解读</p></div></div></section>
<section class="slide"><h1>结果对齐</h1><table class="research-comparison"><thead><tr><th scope="col">口径</th><th scope="col">值</th></tr></thead><tbody><tr><td>甲</td><td>2</td></tr></tbody></table><p class="table-note">口径说明</p></section>
<section class="slide"><h1>对比数值</h1><figure class="chart" data-chart="bar"><script type="application/json">{"labels":["甲","乙"],"values":[2,4]}</script><figcaption>示例数据</figcaption></figure></section>
<section class="slide"><h1>核对原图</h1><figure class="figure-wide"><img src="assets/original.png" alt="原图关系"><figcaption>图号、出处</figcaption></figure></section>
<section class="slide s-end"><h1>最后的判断</h1><p class="closing">提问</p></section>

<!-- 场景简笔画 7 种 -->
<section class="slide"><h1>可见动作</h1><div class="illustrated"><div class="copy"><p>读图任务</p></div><figure><img src="assets/scene.webp" alt="具体动作"><figcaption>非纪实示意</figcaption></figure></div></section>
<section class="slide s-diptych"><h1>变化了一个条件</h1><div class="pair"><figure><img src="assets/a.webp" alt="条件甲"><figcaption>甲</figcaption></figure><figure><img src="assets/b.webp" alt="条件乙"><figcaption>乙</figcaption></figure></div></section>
<section class="slide s-triptych"><h1>三个观察面</h1><div class="triptych"><figure><img src="assets/a.webp" alt="观察甲"><figcaption>甲</figcaption></figure><figure><img src="assets/b.webp" alt="观察乙"><figcaption>乙</figcaption></figure><figure><img src="assets/c.webp" alt="观察丙"><figcaption>丙</figcaption></figure></div></section>
<section class="slide s-quad"><h1>四个相互支撑的观察</h1><div class="everyday-grid"><figure><img src="assets/a.webp" alt="观察甲"><figcaption>观察甲</figcaption></figure><figure><img src="assets/b.webp" alt="观察乙"><figcaption>观察乙</figcaption></figure><figure><img src="assets/c.webp" alt="观察丙"><figcaption>观察丙</figcaption></figure><figure><img src="assets/d.webp" alt="观察丁"><figcaption>观察丁</figcaption></figure></div></section>
<section class="slide s-compare-art"><h1>同一对象的两种条件</h1><div class="compare"><article><h2>甲</h2><p>条件甲</p></article><article><h2>乙</h2><p>条件乙</p></article></div><figure class="compare-art"><img src="assets/pair.webp" alt="两种条件的变化"><figcaption>非纪实示意</figcaption></figure></section>
<section class="slide s-timeline"><h1>同一对象的先后变化</h1><div class="illustrated"><ol class="sequence"><li><time>前一时点</time> 动作甲</li><li><time>后一时点</time> 动作乙</li></ol><figure><img src="assets/scene.webp" alt="随时间变化的对象"><figcaption>非纪实示意</figcaption></figure></div></section>
<section class="slide s-wide"><h1>空间关系</h1><figure class="evidence-preview"><img src="assets/wide.webp" alt="对象的相对位置"><figcaption>一个可核对的区别</figcaption></figure></section>

<!-- 公式 5 种，桥页 1 种 -->
<section class="slide s-setup"><h1>符号对应对象</h1><div class="symbols"><table><tbody><tr><th scope="row">\(x\)</th><td>总量</td></tr></tbody></table><div class="assumptions"><h2>假设</h2><p>同一单位</p></div></div></section>
<!-- s-derive：公式左对齐，理由与公式左边缘对齐。 -->
<section class="slide s-derive"><h1>承重步骤</h1><div class="derive-row"><div class="math-block">\[x=a+b\tag{1}\]</div><p class="why">合并两段。</p></div><div class="derive-row"><div class="math-block">\[b=x-a\tag{2}\]</div><p class="why">从总量中扣掉第一段。</p></div></section>
<section class="slide s-prop"><h1>一条命题</h1><div class="prop-statement"><p>条件为 \(a=b\)。</p><div class="math-block">\[x=2a\]</div></div><p class="proof-idea">两项相同。</p></section>
<section class="slide s-assumption"><h1>撤去一个条件</h1><table><thead><tr><th>假设</th><th>生效处</th><th>撤销后果</th></tr></thead><tbody><tr><td>同一单位</td><td>式（1）</td><td>先换算</td></tr></tbody></table></section>
<section class="slide s-lit"><h1>定位做法</h1><table><thead><tr><th>来源</th><th>做法</th><th>增量</th></tr></thead><tbody><tr><td>条目</td><td>比较口径</td><td>本稿贡献</td></tr></tbody></table></section>
<section class="slide s-math-sketch"><h1>式子里的两段在哪里</h1><div class="illustrated"><div class="copy"><div class="math-block">\[x=a+b\]</div><p>左段对应第一项，<br>右段对应第二项。</p></div><figure><img src="assets/sum-segments.svg" alt="相接的左右两段"><figcaption>两段几何</figcaption></figure></div></section>
```
