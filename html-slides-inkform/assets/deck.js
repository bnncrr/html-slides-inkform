/* Screen controls shared by the per-slide and legacy singleton chrome. */
(() => {
  'use strict';

  const delimiters = [
    { left: '\\(', right: '\\)', display: false },
    { left: '\\[', right: '\\]', display: true }
  ];
  const ignoredTags = ['script', 'noscript', 'style', 'textarea', 'pre', 'code'];
  const fmt = n => String(n).padStart(2, '0');

  function setChrome(slides) {
    const singleton = document.getElementById('chrome');
    const pn = document.getElementById('pn');
    const legacyTitle = singleton && (singleton.querySelector('.deck-title')?.textContent ||
      [...singleton.childNodes].filter(node => node !== pn && !(pn && node.contains(pn)))
        .map(node => node.textContent).join(' ').trim() || (pn && singleton.contains(pn)
        ? singleton.textContent.replace(pn.textContent, '').trim() : singleton.textContent.trim()));
    if (singleton) singleton.dataset.inkformLegacyHidden = '';
    slides.forEach((slide, i) => {
      let header = slide.querySelector('.chrome');
      if (!header && singleton) {
        header = document.createElement('header');
        header.className = 'chrome';
        const name = document.createElement('span');
        name.className = 'deck-title';
        name.textContent = legacyTitle || document.title;
        const number = document.createElement('span');
        number.className = 'page-number';
        number.innerHTML = '<b></b> / <span class="tot"></span>';
        header.append(name, number);
        slide.prepend(header);
      }
      const number = header?.querySelector('.page-number');
      if (!number) return;
      const current = number.querySelector('b');
      const total = number.querySelector('.tot');
      if (current && total) {
        current.textContent = fmt(i + 1);
        total.textContent = fmt(slides.length);
      } else {
        number.textContent = fmt(i + 1) + ' / ' + fmt(slides.length);
      }
      number.setAttribute('aria-label', '第 ' + (i + 1) + ' 页，共 ' + slides.length + ' 页');
    });
  }

  function scaleMath() {
    document.querySelectorAll('.math-block').forEach(block => {
      delete block.dataset.scaled;
      delete block.dataset.tooWide;
      block.style.removeProperty('--math-scale');
      block.style.removeProperty('--math-tag-space');
      const body = block.querySelector('.katex-display > .katex > .katex-html');
      if (!body) return;
      const available = block.getBoundingClientRect().width;
      const tag = body.querySelector(':scope > .tag');
      if (tag && available && block.offsetWidth) {
        const viewportScale = available / block.offsetWidth;
        const tagWidth = tag.getBoundingClientRect().width / viewportScale;
        block.style.setProperty('--math-tag-space', (tagWidth + 24) + 'px');
      }
      const required = body.getBoundingClientRect().width;
      const ratio = available / required;
      if (ratio >= 1 || !Number.isFinite(ratio) || !available) return;
      block.dataset.scaled = ratio;
      block.style.setProperty('--math-scale', ratio);
      if (ratio < 0.85) block.dataset.tooWide = '1';
    });
  }
  window.__scaleMath = scaleMath;

  async function renderMath(slides) {
    window.__mathDone = false;
    const hasMath = slides.some(slide => {
      const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (!node.parentElement.closest(ignoredTags.join(',')) && /\\[([]/.test(node.data)) return true;
      }
      return false;
    });
    try {
      if (hasMath && (typeof window.renderMathInElement !== 'function' || !window.katex)) {
        window.__mathFail = 'katex-not-loaded';
      } else if (hasMath) {
        slides.forEach(slide => window.renderMathInElement(slide, {
          delimiters, ignoredTags, throwOnError: true, trust: false, strict: 'error',
          errorCallback(message, error) {
            window.__mathFail = error?.message || message;
          }
        }));
      }
      await document.fonts.ready;
      scaleMath();
    } catch (error) {
      window.__mathFail = error.message;
    } finally {
      window.__mathDone = true;
    }
  }

  function start() {
    const slides = [...document.querySelectorAll('.slide')];
    const stage = document.getElementById('stage') || slides[0]?.parentElement;
    const seek = document.getElementById('seek');
    const pn = document.getElementById('pn');
    const total = slides.length;
    if (!stage || !total) return;
    if (seek) {
      seek.min = 1;
      seek.max = total;
      seek.step = 1;
      seek.disabled = total < 2;
    }
    setChrome(slides);

    let current = -1;
    function go(index) {
      if (!Number.isFinite(index)) return;
      index = Math.max(0, Math.min(total - 1, Math.trunc(index)));
      if (index === current) return;
      current = index;
      slides.forEach((slide, i) => slide.classList.toggle('active', index === i));
      stage.style.setProperty('--progress', (index + 1) / total);
      if (seek) seek.value = index + 1;
      if (pn && !pn.closest('.chrome')) pn.textContent = fmt(index + 1) + ' / ' + fmt(total);
      const hash = '#' + (index + 1);
      if (location.hash !== hash) history.replaceState(null, '', hash);
      if (typeof window.__afterGo === 'function') window.__afterGo(index);
    }
    const fromHash = () => go((Number.parseInt(location.hash.slice(1), 10) || 1) - 1);
    const fit = () => stage.style.setProperty('--scale', Math.min(innerWidth / 1280, innerHeight / 720));
    fit();
    fromHash();
    addEventListener('resize', fit);
    addEventListener('hashchange', fromHash);
    seek?.addEventListener('input', () => go(seek.valueAsNumber - 1));
    const keys = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, ' ': 1,
      ArrowLeft: -1, ArrowUp: -1, PageUp: -1 };
    addEventListener('keydown', event => {
      if (event.altKey || event.ctrlKey || event.metaKey ||
          event.target.closest?.('a,button,input,select,textarea,video,[contenteditable]')) return;
      if (event.key === 'Home') go(0);
      else if (event.key === 'End') go(total - 1);
      else if (Object.hasOwn(keys, event.key)) go(current + keys[event.key]);
      else return;
      event.preventDefault();
    });
    let lastWheel = -Infinity;
    addEventListener('wheel', event => {
      if (event.ctrlKey || !event.deltaY || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
      const now = performance.now();
      if (now - lastWheel < 650) return;
      lastWheel = now;
      go(current + Math.sign(event.deltaY));
    }, { passive: true });
    let touchX = null;
    stage.addEventListener('touchstart', event => {
      touchX = event.touches.length === 1 && !event.target.closest?.('video,a,#seek')
        ? event.touches[0].clientX : null;
    }, { passive: true });
    stage.addEventListener('touchend', event => {
      if (touchX === null) return;
      const delta = event.changedTouches[0].clientX - touchX;
      touchX = null;
      if (Math.abs(delta) > 50) go(current - Math.sign(delta));
    }, { passive: true });
    addEventListener('beforeprint', scaleMath);
    addEventListener('afterprint', scaleMath);
    if (!document.querySelector('figure.chart')) window.__chartsDone = true;
    renderMath(slides);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
