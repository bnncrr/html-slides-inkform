#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const katex = require(path.join(__dirname, '../vendor/katex/katex.min.js'));

const quiet = process.argv[2] === '--json';
const filename = process.argv[quiet ? 3 : 2];
if (!filename) {
  console.error('用法：node validate_math.js <index.html>');
  process.exit(2);
}

const raw = fs.readFileSync(filename, 'utf8');
const masked = raw.replace(
  /<!--[\s\S]*?-->|<(script|style|noscript|pre|code|textarea)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,
  match => match.replace(/[^\n]/g, ' ')
);
const entities = /&(?:lt|gt|amp|quot|apos|nbsp|#\d+|#x[\da-f]+);/gi;
function decode(source) {
  const named = { lt: '<', gt: '>', amp: '&', quot: '"', apos: "'", nbsp: ' ' };
  return source.replace(entities, entity => {
    const key = entity.slice(1, -1).toLowerCase();
    if (!key.startsWith('#')) return named[key];
    const value = key.startsWith('#x') ? parseInt(key.slice(2), 16) : Number(key.slice(1));
    if (value <= 0 || value > 0x10ffff || (value >= 0xd800 && value <= 0xdfff)) {
      throw new Error('无效的数字实体 ' + entity);
    }
    return String.fromCodePoint(value);
  });
}

const pages = [];
let current = null;
let formula = null;
let line = 1;
let offset = 0;
let errors = 0;
const tags = [];
let paragraph = '';
const tagPattern = /^<\/?[A-Za-z][\w:.-]*(?:[^<>"']|"[^"]*"|'[^']*')*>/;
const voidTags = new Set('area base br col embed hr img input link meta param source track wbr'.split(' '));

function report(page, atLine, message) {
  errors++;
  console.error(`${filename}:${atLine}（第 ${page?.page || '?'} 页） ${message}`);
}

function flush() {
  if (current && /(^|[^\\])\$[^$\n]+\$/.test(paragraph)) {
    report(current, line, '正文存在 $...$ 定界符');
  }
  paragraph = '';
}

function advance(length) {
  line += (masked.slice(offset, offset + length).match(/\n/g) || []).length;
  offset += length;
}

while (offset < masked.length) {
  const lineAt = line;
  const symbol = masked[offset];
  const pair = masked.slice(offset, offset + 2);
  if (formula) {
    if (pair === formula.end) {
      const { start, display, page } = formula;
      const source = masked.slice(start + 2, offset).trim();
      if (!source) report(page, formula.line, '空公式');
      else if (/<|&/.test(source.replace(entities, ''))) {
        report(page, formula.line, '公式跨 HTML 标签，或含有裸 < / &（请用实体）');
      } else {
        try {
          katex.renderToString(decode(source), {
            displayMode: display, throwOnError: true, strict: 'error', trust: false
          });
          page[display ? 'display' : 'inline']++;
        } catch (error) {
          report(page, formula.line, error.message);
        }
      }
      formula = null;
      advance(2);
      continue;
    }
    if (['\\(', '\\[', '\\)', '\\]'].includes(pair)) {
      report(formula.page, formula.line, '未正确闭合的公式定界符');
      formula = null;
    } else if (symbol === '<' && /^<\/(section|div|p|td|th|li|span|h1)\b/i.test(masked.slice(offset))) {
      report(formula.page, formula.line, '公式缺闭合定界符或跨标签');
      formula = null;
    } else {
      advance(1);
      continue;
    }
  }

  if (symbol === '<') {
    const tag = tagPattern.exec(masked.slice(offset))?.[0];
    if (tag) {
      flush();
      const [, closing, rawName] = /^<(\/?)([\w:.-]+)/.exec(tag);
      const name = rawName.toLowerCase();
      if (closing) {
        const index = tags.findLastIndex(entry => entry.name === name);
        if (index !== -1) {
          if (tags.slice(index).some(entry => entry.slide)) current = null;
          tags.length = index;
        }
      } else if (!voidTags.has(name) && !tag.endsWith('/>')) {
        const cls = /\sclass\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
        const slide = name !== 'html' && name !== 'body' && !!cls &&
          cls.slice(1).find(value => value !== undefined).split(/\s+/).includes('slide');
        tags.push({ name, slide });
        if (slide) {
          current = { page: pages.length + 1, inline: 0, display: 0 };
          pages.push(current);
        }
      }
      advance(tag.length);
      continue;
    }
  }
  if (current && (pair === '\\(' || pair === '\\[')) {
    flush();
    formula = { start: offset, line: lineAt, page: current, display: pair === '\\[',
      end: pair === '\\[' ? '\\]' : '\\)' };
    advance(2);
  } else if (current && (pair === '\\)' || pair === '\\]')) {
    report(current, line, '孤立的闭合定界符');
    advance(2);
  } else {
    paragraph += symbol;
    advance(1);
  }
}
flush();
if (formula) report(formula.page, formula.line, '页末存在未闭合的公式');
if (!pages.length) report(null, 1, '没有 .slide');

if (quiet) {
  console.log(JSON.stringify(pages));
} else {
  for (const p of pages) console.log(`第 ${String(p.page).padStart(2, '0')} 页  行内 ${p.inline}  行间 ${p.display}`);
  const inline = pages.reduce((sum, p) => sum + p.inline, 0);
  const display = pages.reduce((sum, p) => sum + p.display, 0);
  console.log(`KaTeX ${katex.version} 严格解析${errors ? '失败' : '通过'}：${pages.length} 页，行内 ${inline}，行间 ${display}，错误 ${errors}`);
}
process.exitCode = errors ? 1 : 0;
