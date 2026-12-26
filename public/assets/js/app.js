/* SCRAP SPA: router, page transitions, language switcher, reveal animations. */
import { h, $, $$, icon, safeUrl, safeImg, reducedMotion, sleep } from './util.js';
import * as api from './api.js';
import { initMusic } from './music.js';
import { initFx } from './fx.js';
import { t, S, getLang, otherLang, setLang, initLang, onLangChange, applyStatic, errorText } from './i18n.js';
import { match, notFound, shared, parseOrder, NAV_DEFAULT, loadAccount } from './views.js';
import { createSmoke } from './smoke.js';

/* Preview mode: an admin viewing UNPUBLISHED (draft) changes. Never counted as a visit. */
const PREVIEW = (() => {
  try { if (new URLSearchParams(location.search).has('preview')) sessionStorage.setItem('scrap_preview', '1'); return sessionStorage.getItem('scrap_preview') === '1'; } catch (e) { return false; }
})();
const outlet = $('#view');
const veil = $('#veil');
let navSeq = 0;
let currentUrl = location.pathname + location.search;
let revealIO = null;
let smoke = null;

/* ---------------------------------------------------------------- head/meta */
function setMeta(title, desc) {
  const brand = 'SCRAP';
  document.title = title && title !== brand ? `${title} | ${brand}` : `${brand} | ${S(shared.settings, 'site_tagline')}`.replace(/ \| $/, '');
  const d = $('meta[name="description"]');
  if (d && desc) d.setAttribute('content', String(desc).slice(0, 300));
  const ogT = $('meta[property="og:title"]'); if (ogT) ogT.setAttribute('content', document.title);
  const ogD = $('meta[property="og:description"]'); if (ogD && desc) ogD.setAttribute('content', String(desc).slice(0, 300));
  const c = $('link[rel="canonical"]');
  if (c) c.setAttribute('href', location.origin + location.pathname + (getLang() === 'en' ? '?lang=en' : ''));
}

/* ------------------------------------------------------------ branding/chrome */
function applyBranding() {
  const st = shared.settings;
  const logo = safeImg(S(st, 'logo_image'));
  $$('.brand-mark').forEach((el) => {
    el.replaceChildren(logo ? h('img', { src: logo, alt: '', width: 40, height: 40 }) : h('img', { src: '/assets/art/logo.svg', alt: '', width: 40, height: 40 }));
  });
  const bg = safeImg(S(st, 'page_bg_image'));
  document.body.style.setProperty('--page-bg', bg ? `url("${bg}")` : 'none');
  const accent = S(st, 'accent_color');
  if (/^#[0-9a-f]{6}$/i.test(accent)) document.documentElement.style.setProperty('--red', accent);
  applyDesign(st);
  const nm = S(st, 'site_name');
  $$('.brand-word').forEach((el) => { el.textContent = nm || 'SCRAP'; });
  smoke && smoke.configure({ smoke: parseInt(S(st, 'smoke_intensity') || '60', 10), glow: parseInt(S(st, 'glow_intensity') || '60', 10), color: accent });
  renderFooter();
}

const FONT_AR = { cairo: "'Cairo','Segoe UI',Tahoma,system-ui,sans-serif", system: "'Segoe UI',Tahoma,system-ui,sans-serif", serif: "Georgia,'Times New Roman',serif" };
const FONT_EN = { rajdhani: "'Rajdhani','Inter','Segoe UI',system-ui,sans-serif", inter: "'Inter','Segoe UI',system-ui,sans-serif", system: "'Segoe UI',system-ui,sans-serif", mono: "ui-monospace,Menlo,Consolas,monospace" };
const FONT_BODY_EN = { rajdhani: "'Inter','Segoe UI',system-ui,sans-serif", inter: "'Inter','Segoe UI',system-ui,sans-serif", system: "'Segoe UI',system-ui,sans-serif", mono: "ui-monospace,Menlo,Consolas,monospace" };
function applyDesign(st) {
  const r = document.documentElement.style;
  const color = (k, v) => { const c = S(st, k); if (/^#[0-9a-f]{6}$/i.test(c)) r.setProperty(v, c); else r.removeProperty(v); };
  color('bg_color', '--bg'); color('text_color', '--text'); color('accent2_color', '--red-2');
  const fa = FONT_AR[S(st, 'font_ar')], fe = FONT_EN[S(st, 'font_en')];
  fa ? r.setProperty('--font-ar', fa) : r.removeProperty('--font-ar');
  fe ? (r.setProperty('--font-en', fe), r.setProperty('--font-body-en', FONT_BODY_EN[S(st, 'font_en')])) : (r.removeProperty('--font-en'), r.removeProperty('--font-body-en'));
  const w = parseInt(S(st, 'content_width'), 10);
  w >= 900 && w <= 1500 ? r.setProperty('--maxw', w + 'px') : r.removeProperty('--maxw');
  buildNav(st);
  renderAnnounce(st);
}

const NAV_PATH = { home: '/', news: '/news', gang: '/gang', shop: '/shop', sell: '/sell', join: '/join' };
function buildNav(st) {
  const nav = $('#nav');
  const links = parseOrder(S(st, 'nav_items'), NAV_DEFAULT).filter((x) => x.on && x.key !== 'join').map(({ key }) =>
    h('a', { href: NAV_PATH[key], 'data-link': '', 'data-nav': NAV_PATH[key] }, S(st, 'nav_' + key) || t('nav.' + key)));
  const pages = (shared.menuPages || []).map((p) => h('a', { href: '/p/' + p.slug, 'data-link': '', 'data-nav': '/p/' + p.slug }, getLang() === 'ar' ? p.title_ar : p.title_en));
  const joinOn = parseOrder(S(st, 'nav_items'), NAV_DEFAULT).find((x) => x.key === 'join').on;
  const join = joinOn ? [h('a', { href: '/join', 'data-link': '', 'data-nav': '/join', class: 'nav-cta' }, S(st, 'nav_join') || t('nav.join'))] : [];
  nav.replaceChildren(...links, ...pages, ...join);
  setActiveNav(currentNav);
}

let currentNav = '';
function renderAnnounce(st) {
  let bar = $('#announce');
  const text = S(st, 'announce_text');
  if (S(st, 'announce_on') !== '1' || !text) { bar && bar.remove(); return; }
  if (!bar) { bar = h('div', { id: 'announce', class: 'announce', role: 'status' }); document.body.prepend(bar); }
  const url = safeUrl(S(st, 'announce_url'));
  bar.replaceChildren(url ? h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, text) : h('span', null, text));
}

function renderAccountLink() {
  const a = $('#account-link');
  if (!a) return;
  const who = shared.account;
  a.querySelector('span').textContent = who ? who.display : t('acc.menu');
  a.classList.toggle('is-in', !!who);
}
window.addEventListener('scrap:account', () => { renderAccountLink(); });
window.addEventListener('scrap:navigate', (e) => { if (typeof e.detail === 'string') navigate(e.detail); });

function renderFooter() {
  const st = shared.settings;
  const social = [['url_discord', 'discord', 'Discord'], ['url_youtube', 'youtube', 'YouTube'], ['url_x', 'x', 'X'], ['url_twitch', 'twitch', 'Twitch']]
    .map(([k, ic, name]) => [safeUrl(S(st, k)), ic, name]).filter(([u]) => u);
  $('#footer-social').replaceChildren(...social.map(([u, ic, name]) =>
    h('a', { class: 'social', href: u, target: '_blank', rel: 'noopener noreferrer', 'aria-label': `${name} ${t('common.newTab')}` }, icon(ic))));
  $('#footer-text').textContent = S(st, 'footer_text');
  $('#footer-tagline').textContent = S(st, 'site_tagline');
}

function setActiveNav(path) {
  currentNav = path;
  $$('[data-nav]').forEach((a) => {
    const on = a.dataset.nav === path;
    a.classList.toggle('is-active', on);
    if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
}

/* -------------------------------------------------------------- reveal/counters */
function observe() {
  if (revealIO) revealIO.disconnect();
  const els = $$('.reveal:not(.is-in)', outlet);
  if (reducedMotion() || !('IntersectionObserver' in window)) { els.forEach((e) => e.classList.add('is-in')); runCounters(); return; }
  revealIO = new IntersectionObserver((entries) => {
    entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('is-in'); revealIO.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  els.forEach((e, i) => { e.style.setProperty('--d', e.style.getPropertyValue('--d') || `${(i % 4) * 70}ms`); revealIO.observe(e); });
  runCounters();
}

function runCounters() {
  $$('[data-count]', outlet).forEach((el) => {
    const end = parseInt(el.dataset.count, 10), pre = el.dataset.pre || '', post = el.dataset.post || '';
    const fmt = (n) => pre + n.toLocaleString('en-US') + post;
    if (reducedMotion() || !Number.isFinite(end)) { el.textContent = fmt(end || 0); return; }
    const t0 = performance.now(), dur = 1400;
    const tick = (now) => {
      const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = fmt(Math.round(end * e));
      if (k < 1) requestAnimationFrame(tick);
    };
    el.textContent = fmt(0); requestAnimationFrame(tick);
  });
}
window.addEventListener('scrap:content', () => requestAnimationFrame(observe));

/* ------------------------------------------------------------------- render */
async function transitionOut() {
  if (reducedMotion()) return;
  veil.classList.add('is-on');
  outlet.classList.add('is-leaving');
  await sleep(230);
}
function transitionIn() {
  outlet.classList.remove('is-leaving');
  veil.classList.remove('is-on');
}

function showLoading() {
  outlet.replaceChildren(h('div', { class: 'loading', role: 'status' }, h('span', { class: 'spinner' }), h('span', { class: 'sr-only' }, t('common.loading'))));
}

async function render(url, { animate = true, keepScroll = false } = {}) {
  const seq = ++navSeq;
  const m = match(url.pathname);
  if (animate) await transitionOut();
  if (seq !== navSeq) return;
  let result;
  try {
    if (!m) result = notFound();
    else {
      showLoading();
      result = await m.view({ params: m.params, url });
    }
  } catch (e) {
    if (e.status === 404) result = notFound();
    else result = { title: '', node: h('section', { class: 'container notice-box' }, h('p', null, errorText(e)),
      h('button', { class: 'btn btn-ghost', type: 'button', onclick: () => render(new URL(location.href), { animate: false }) }, t('common.retry'))) };
  }
  if (seq !== navSeq) return;
  outlet.replaceChildren(result.node);
  setMeta(result.title, result.desc);
  setActiveNav(m ? (m.nav === '/p' ? url.pathname : m.nav) : '');
  document.body.dataset.page = m ? m.nav : '404';
  if (!keepScroll) window.scrollTo(0, 0);
  transitionIn();
  observe();
  if (!keepScroll) { outlet.setAttribute('tabindex', '-1'); outlet.focus({ preventScroll: true }); }
}

function hit() { if (!PREVIEW) api.post('/api/hit', { path: location.pathname }).catch(() => {}); }

function navigate(href, { replace = false } = {}) {
  const url = new URL(href, location.origin);
  if (url.origin !== location.origin) { location.href = href; return; }
  const next = url.pathname + url.search;
  if (next === currentUrl && !url.hash) return;
  history[replace ? 'replaceState' : 'pushState']({}, '', next + url.hash);
  currentUrl = next;
  closeMenu();
  hit();
  render(url);
}

document.addEventListener('click', (e) => {
  const a = e.target.closest('a[data-link]');
  if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target) return;
  e.preventDefault();
  navigate(a.getAttribute('href'));
});
window.addEventListener('popstate', () => { hit(); currentUrl = location.pathname + location.search; render(new URL(location.href), { animate: false, keepScroll: true }); });

/* ---------------------------------------------------------------- mobile nav */
const menuBtn = $('#menu-btn'), nav = $('#nav');
function closeMenu() { document.body.classList.remove('menu-open'); menuBtn.setAttribute('aria-expanded', 'false'); }
menuBtn.addEventListener('click', () => {
  const open = !document.body.classList.contains('menu-open');
  document.body.classList.toggle('menu-open', open);
  menuBtn.setAttribute('aria-expanded', String(open));
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeMenu(); });
document.addEventListener('click', (e) => { if (document.body.classList.contains('menu-open') && !e.target.closest('#nav, #menu-btn')) closeMenu(); });

/* ------------------------------------------------------------ language switch */
function syncLangButtons() {
  $$('.lang-btn').forEach((b) => {
    const on = b.dataset.lang === getLang();
    b.classList.toggle('is-active', on);
    b.setAttribute('aria-pressed', String(on));
  });
  const sw = $('#lang-switch');
  if (sw) sw.dataset.active = getLang();
}
$$('.lang-btn').forEach((b) => b.addEventListener('click', () => { if (b.dataset.lang !== getLang()) setLang(b.dataset.lang); }));

onLangChange(async () => {
  syncLangButtons();
  applyBranding();            // footer + site text follow the language
  renderAccountLink();
  api.get; // (cache is language independent: the API returns both languages)
  await render(new URL(location.href), { animate: false, keepScroll: true });
});

/* -------------------------------------------------------------------- boot */
function readBoot() {
  const el = $('#boot-data');
  try { const d = JSON.parse(el.textContent); shared.settings = d.settings || {}; shared.categories = d.categories || []; shared.menuPages = d.menu_pages || []; } catch (e) { /* refetched below */ }
}

async function refreshBoot() {
  try {
    const d = await api.get(PREVIEW ? '/api/admin/preview-boot' : '/api/boot', { fresh: true });
    shared.settings = d.settings; shared.categories = d.categories; shared.menuPages = d.menu_pages || [];
  } catch (e) { /* keep embedded data */ }
}

async function start() {
  readBoot();
  initLang();
  syncLangButtons();
  smoke = createSmoke($('#smoke'));
  if (PREVIEW) await refreshBoot();
  applyBranding();
  smoke.start();
  if (!PREVIEW) await loadAccount();
  renderAccountLink();
  await render(new URL(location.href), { animate: false });
  document.body.classList.add('is-ready');
  if (S(shared.settings, 'music_on') !== '0') initMusic();
  initFx();
  hit();
  refreshBoot().then(() => { applyBranding(); });
  if (PREVIEW) {
    document.body.append(h('div', { class: 'preview-ribbon' }, getLang() === 'ar' ? 'وضع المعاينة — التعديلات غير منشورة' : 'PREVIEW — unpublished changes'));
    /* live updates from the admin visual editor (same origin only) */
    window.addEventListener('message', (e) => {
      if (e.origin !== location.origin || !e.data || e.data.type !== 'scrap-preview') return;
      if (e.data.settings && typeof e.data.settings === 'object') { Object.assign(shared.settings, e.data.settings); applyBranding(); render(new URL(location.href), { animate: false, keepScroll: true }); }
    });
  }
  if ('serviceWorker' in navigator) { /* intentionally none: content is dynamic and edited live */ }
}

start();
