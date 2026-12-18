/* DOM helpers. Everything is built with createElement/textContent, never innerHTML with user data. */

export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v === false || v == null) continue;
      if (k === 'class') el.className = v;
      else if (k === 'style' && typeof v === 'object') {
        for (const [p, val] of Object.entries(v)) {
          if (p.startsWith('--')) el.style.setProperty(p, val);
          else el.style[p] = val;
        }
      }
      else if (k === 'dataset') Object.assign(el.dataset, v);
      else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (v === true) el.setAttribute(k, '');
      else el.setAttribute(k, String(v));
    }
  }
  append(el, children);
  return el;
}

export function append(el, children) {
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
export const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function debounce(fn, ms = 250) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

/* Static, trusted icon paths (24x24, stroke based). */
const ICONS = {
  gun: 'M3 9h13l2 2h3v3h-6l-1 5H8l1-5H3zM6 9V7h7v2',
  blade: 'M15 4l5-1-1 5-9 9-4-4zM7 16l-3 3M6 14l4 4',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z',
  chip: 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
  wheel: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 10a2 2 0 100 4 2 2 0 000-4zM12 3v7M12 14v7M3 12h7M14 12h7',
  mask: 'M4 5c4-2 12-2 16 0v7c0 4-3.5 7-8 8-4.5-1-8-4-8-8zM8 10l3 1M16 10l-3 1M9 16h6M10 16v2M12 16v2M14 16v2',
  skull: 'M5 11a7 7 0 1114 0c0 2-1 3-2 4v3H7v-3c-1-1-2-2-2-4zM9 12h.01M15 12h.01M10 18v2M14 18v2',
  bolt: 'M13 2L4 14h7l-1 8 9-12h-7z',
  discord: 'M7 8c3-1 7-1 10 0 2 3 3 6 3 9-2 1.5-4 2-5 2l-1-2c-1 .2-2 .2-3 0l-1 2c-1 0-3-.5-5-2 0-3 1-6 3-9zM9.5 12.5h.01M14.5 12.5h.01',
  youtube: 'M3 8c0-2 1-3 3-3h12c2 0 3 1 3 3v8c0 2-1 3-3 3H6c-2 0-3-1-3-3zM10 9l5 3-5 3z',
  x: 'M5 4l14 16M19 4L5 20',
  twitch: 'M4 4h16v11l-4 4h-4l-3 3v-3H4zM10 8v4M15 8v4',
  arrow: 'M5 12h14M13 6l6 6-6 6',
  search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4',
  menu: 'M4 7h16M4 12h16M4 17h16',
  close: 'M6 6l12 12M18 6L6 18',
  coin: 'M12 3a9 9 0 100 18 9 9 0 000-18zM15 9h-4a1.5 1.5 0 000 3h2a1.5 1.5 0 010 3H9',
  check: 'M5 12l5 5 9-10',
  link: 'M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3A4 4 0 0011 18.7l1-1',
};

export function icon(name, cls = '') {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.8');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('class', ('icon ' + cls).trim());
  const p = document.createElementNS(ns, 'path');
  p.setAttribute('d', ICONS[name] || ICONS.bolt);
  svg.append(p);
  return svg;
}

export function safeUrl(u) {
  return typeof u === 'string' && /^https?:\/\//i.test(u) ? u : '';
}

export function safeImg(u) {
  return typeof u === 'string' && /^\/(uploads|assets)\/[\w./-]+$/.test(u) && !u.includes('..') ? u : '';
}
