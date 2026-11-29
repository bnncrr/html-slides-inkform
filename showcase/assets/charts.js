/* charts.js —— 黑白极简图表渲染器（无依赖，离线可用）
 *
 * 用法：在 deck 里放
 *   <figure class="chart" data-chart="line">
 *     <script type="application/json">
 *       {"labels":["2019","2020","2021"],"series":[{"name":"A","values":[1,2,3]}]}
 *     </script>
 *     <figcaption>图 1：…… 来源：……</figcaption>
 *   </figure>
 *
 * 支持：line / bar / histogram / donut
 * 设计约束：纯黑白灰、无阴影、无渐变、清晰轴线、文字用正文字体；
 * 输出 SVG，PDF 里保持矢量（文字可选中）。
 */
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  var INK = '#111111', MUTED = '#5e5e5e', AXIS = '#c8c8c8', SOFT = '#8a8a8a';
  var PIE = ['#111111', '#4d4d4d', '#8a8a8a', '#bdbdbd', '#e6e6e6', '#f2f2f2'];

  function el(name, attrs) {
    var n = document.createElementNS(NS, name);
    for (var k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
    return n;
  }
  function txt(x, y, s, o) {
    o = o || {};
    var t = el('text', {
      x: x, y: y, fill: o.fill || MUTED, 'font-size': o.size || 17,
      'font-weight': o.weight || 400, 'text-anchor': o.anchor || 'start',
      'font-family': 'inherit'
    });
    t.textContent = s;
    return t;
  }
  function unitOf(u) { return u ? (/^[A-Za-z%‰]/.test(u) ? u : ' ' + u) : ''; }
  function fmt(v) {
    if (Math.abs(v) >= 1000) return v.toLocaleString('en-US');
    if (Number.isInteger(v)) return String(v);
    return (Math.round(v * 100) / 100).toString();
  }
  function niceMax(v) {
    if (v <= 0) return 1;
    var p = Math.pow(10, Math.floor(Math.log10(v)));
    var cands = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
    for (var i = 0; i < cands.length; i++) if (cands[i] * p >= v) return cands[i] * p;
    return 10 * p;
  }

  function renderLine(fig, cfg) {
    var W = 1040, H = cfg.height || 380;
    var L = 84, R = 28, T = cfg.series && cfg.series.length > 1 ? 58 : 24, B = 58;
    var pw = W - L - R, ph = H - T - B;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img' });

    var all = [];
    cfg.series.forEach(function (s) { s.values.forEach(function (v) { all.push(v); }); });
    var yMin = cfg.yMin !== undefined ? cfg.yMin : Math.min(0, Math.min.apply(null, all));
    var yMax = cfg.yMax !== undefined ? cfg.yMax : niceMax(Math.max.apply(null, all) * 1.08);
    if (cfg.yMax === undefined && yMax <= yMin) yMax = yMin + 1;
    var ticks = 4;
    function x(i) { return L + (cfg.labels.length === 1 ? pw / 2 : i * pw / (cfg.labels.length - 1)); }
    function y(v) { return T + ph - (v - yMin) / (yMax - yMin) * ph; }

    for (var i = 0; i <= ticks; i++) {
      var val = yMin + (yMax - yMin) * i / ticks;
      var yy = y(val);
      svg.appendChild(el('line', { x1: L - 5, y1: yy, x2: L, y2: yy, stroke: AXIS, 'stroke-width': 1 }));
      svg.appendChild(txt(L - 12, yy + 5, fmt(val) + unitOf(cfg.unit), { anchor: 'end' }));
    }

    cfg.labels.forEach(function (lab, i2) {
      svg.appendChild(txt(x(i2), H - 24, lab, { anchor: 'middle' }));
    });

    cfg.series.forEach(function (s, si) {
      var color = s.color || (si === 0 ? INK : SOFT);
      var dash = s.dashed ? '7 7' : null;
      var d = s.values.map(function (v, i2) { return (i2 ? 'L' : 'M') + x(i2).toFixed(1) + ' ' + y(v).toFixed(1); }).join(' ');
      svg.appendChild(el('path', {
        d: d, fill: 'none', stroke: color, 'stroke-width': si === 0 ? 2.6 : 2,
        'stroke-dasharray': dash, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'
      }));
      s.values.forEach(function (v, i2) {
        svg.appendChild(el('circle', {
          cx: x(i2), cy: y(v), r: si === 0 ? 4.2 : 3.4,
          fill: '#fff', stroke: color, 'stroke-width': 2
        }));
      });
    });

    if (cfg.series.length > 1) {
      var lx = L;
      cfg.series.forEach(function (s, si) {
        var color = s.color || (si === 0 ? INK : SOFT);
        svg.appendChild(el('line', { x1: lx, y1: 28, x2: lx + 26, y2: 28, stroke: color, 'stroke-width': 2.6, 'stroke-dasharray': s.dashed ? '7 7' : null }));
        var t = txt(lx + 34, 34, s.name, { size: 18, fill: INK });
        svg.appendChild(t);
        lx += 44 + s.name.length * 18;
      });
    }
    return svg;
  }

  function renderBars(fig, cfg, histogram) {
    var W = 1040, H = cfg.height || 380;
    var L = 84, R = 28, T = 28, B = 58;
    var pw = W - L - R, ph = H - T - B;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img' });
    var vals = cfg.values || (cfg.series && cfg.series[0].values) || [];
    var yMax = cfg.yMax !== undefined ? cfg.yMax : niceMax(Math.max.apply(null, vals) * 1.12);
    var n = vals.length;
    var band = pw / n;
    var bw = histogram ? band * 0.94 : Math.min(150, band * 0.56);

    for (var i = 0; i <= 4; i++) {
      var val = yMax * i / 4, yy = T + ph - val / yMax * ph;
      svg.appendChild(el('line', { x1: L - 5, y1: yy, x2: L, y2: yy, stroke: AXIS, 'stroke-width': 1 }));
      svg.appendChild(txt(L - 12, yy + 5, fmt(val) + unitOf(cfg.unit), { anchor: 'end' }));
    }

    vals.forEach(function (v, i2) {
      var h = v / yMax * ph;
      var cx = L + band * i2 + band / 2;
      svg.appendChild(el('rect', {
        x: cx - bw / 2, y: T + ph - h, width: bw, height: h,
        fill: cfg.color || INK
      }));
      if (!histogram || cfg.valueLabels) {
        svg.appendChild(txt(cx, T + ph - h - 10, fmt(v), { anchor: 'middle', size: 20, fill: INK, weight: 650 }));
      }
      if (cfg.labels) svg.appendChild(txt(cx, H - 24, cfg.labels[i2], { anchor: 'middle' }));
    });
    svg.appendChild(el('line', { x1: L, y1: T, x2: L, y2: T + ph, stroke: AXIS, 'stroke-width': 1.4 }));
    svg.appendChild(el('line', { x1: L, y1: T + ph, x2: W - R, y2: T + ph, stroke: AXIS, 'stroke-width': 1.4 }));
    return svg;
  }

  function renderDonut(fig, cfg) {
    var H = cfg.height || 380, W = 1040, R = 28;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img' });
    var data = cfg.values.map(function (v, i) { return { label: cfg.labels[i], value: v, color: PIE[i % PIE.length] }; });
    var total = data.reduce(function (a, b) { return a + b.value; }, 0);
    var cx = 300, cy = H / 2, r = Math.min(140, H / 2 - 30), thick = 44;
    var start = -Math.PI / 2;

    data.forEach(function (d) {
      if (!d.value) return;
      if (d.value === total) {
        svg.appendChild(el('circle', { cx: cx, cy: cy, r: r - thick / 2,
          fill: 'none', stroke: d.color, 'stroke-width': thick }));
        return;
      }
      var ang = d.value / total * Math.PI * 2;
      var end = start + ang;
      var large = ang > Math.PI ? 1 : 0;
      var x1 = cx + r * Math.cos(start), y1 = cy + r * Math.sin(start);
      var x2 = cx + r * Math.cos(end), y2 = cy + r * Math.sin(end);
      var x3 = cx + (r - thick) * Math.cos(end), y3 = cy + (r - thick) * Math.sin(end);
      var x4 = cx + (r - thick) * Math.cos(start), y4 = cy + (r - thick) * Math.sin(start);
      var dPath = 'M' + x1 + ' ' + y1 + ' A' + r + ' ' + r + ' 0 ' + large + ' 1 ' + x2 + ' ' + y2 +
                  ' L' + x3 + ' ' + y3 + ' A' + (r - thick) + ' ' + (r - thick) + ' 0 ' + large + ' 0 ' + x4 + ' ' + y4 + ' Z';
      svg.appendChild(el('path', { d: dPath, fill: d.color, stroke: '#fff', 'stroke-width': 2 }));
      start = end;
    });

    svg.appendChild(txt(cx, cy - 4, cfg.centerValue !== undefined ? cfg.centerValue : fmt(total),
      { anchor: 'middle', size: 44, fill: INK, weight: 650 }));
    svg.appendChild(txt(cx, cy + 28, cfg.centerLabel || '合计', { anchor: 'middle', size: 17 }));

    var lx = 560, ly = cy - (data.length * 44) / 2 + 20;
    data.forEach(function (d) {
      svg.appendChild(el('rect', { x: lx, y: ly - 13, width: 14, height: 14, fill: d.color }));
      svg.appendChild(txt(lx + 26, ly, d.label, { size: 20, fill: INK }));
      var pct = (d.value / total * 100).toFixed(1) + '%';
      svg.appendChild(txt(W - R, ly, pct, { size: 20, fill: INK, anchor: 'end', weight: 600 }));
      ly += 44;
    });
    return svg;
  }

  function render(fig) {
    if (fig.querySelector('svg')) return;
    var node = fig.querySelector('script[type="application/json"]');
    if (!node) throw new Error('chart is missing its JSON data');
    var cfg = JSON.parse(node.textContent);
    var kind = fig.getAttribute('data-chart') || cfg.type || 'line';
    var svg = kind === 'line' ? renderLine(fig, cfg)
            : kind === 'donut' || kind === 'pie' ? renderDonut(fig, cfg)
            : renderBars(fig, cfg, kind === 'histogram');
    svg.setAttribute('aria-label', fig.querySelector('figcaption')?.textContent.trim() || cfg.labels.join('、'));
    node.parentNode.insertBefore(svg, node);
  }

  function run() {
    document.querySelectorAll('figure.chart').forEach(function (fig) {
      try { render(fig); }
      catch (e) {
        fig.setAttribute('data-chart-error', e && e.message ? e.message : String(e));
        console.error('chart render error:', e);
      }
    });
    window.__chartsDone = true;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
  else run();
})();
