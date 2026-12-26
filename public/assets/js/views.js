/* Page views. Each view returns { title, desc?, node } and is re-run when the language changes. */
import { h, icon, safeUrl, safeImg } from './util.js';
import * as api from './api.js';
import { t, L, S, getLang, fmtDate, fmtNum, errorText, addStrings } from './i18n.js';

export const shared = { settings: {}, categories: [], menuPages: [], account: null, loginRequired: true, turnstile: '' };

/* visitor account state: the CSRF token travels with every mutating request */
export function setAccount(acc) {
  shared.account = acc || null;
  api.session.csrf = acc ? acc.csrf : '';
  window.dispatchEvent(new CustomEvent('scrap:account'));
}
export async function loadAccount() {
  try { const r = await api.get('/api/account/me', { fresh: true }); shared.loginRequired = r.login_required !== false; shared.turnstile = r.turnstile || ''; setAccount(r.account); } catch (e) { /* offline: stay signed out */ }
}
/* Cloudflare Turnstile (free CAPTCHA): the widget fills a hidden token that we send as cf_token */
let tsLoading = null;
const loadTurnstile = () => tsLoading || (tsLoading = new Promise((res, rej) => {
  if (window.turnstile) return res(window.turnstile);
  const s = document.createElement('script');
  s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'; s.async = true;
  s.onload = () => res(window.turnstile); s.onerror = () => { tsLoading = null; rej(new Error('turnstile')); };
  document.head.append(s);
}));
function captcha() {
  const box = h('div', { class: 'captcha' });
  const state = { token: '', id: null };
  if (shared.turnstile) {
    loadTurnstile().then((ts) => { state.id = ts.render(box, { sitekey: shared.turnstile, theme: 'dark', language: getLang(),
      callback: (tok) => { state.token = tok; }, 'expired-callback': () => { state.token = ''; }, 'error-callback': () => { state.token = ''; } }); }).catch(() => { /* blocked: the server decides */ });
  }
  state.reset = () => { state.token = ''; if (state.id !== null && window.turnstile) window.turnstile.reset(state.id); };
  return { box, state };
}
const goto = (href) => window.dispatchEvent(new CustomEvent('scrap:navigate', { detail: href }));
const loginGate = () => h('div', { class: 'panel need-login' }, h('p', null, t('acc.need')),
  link('/account?next=' + encodeURIComponent(location.pathname), { class: 'btn btn-primary btn-lg' }, h('span', null, t('acc.needBtn'))));

addStrings({
  ar: { 'order.title': 'اطلب هذا العنصر', 'order.buyer': 'اسمك في اللعبة', 'order.discord': 'حساب ديسكورد', 'order.qty': 'الكمية', 'order.note': 'ملاحظة (اختياري)',
    'order.submit': 'إرسال الطلب', 'order.sending': 'جارٍ الإرسال…', 'order.success': 'وصل طلبك! سنفتح لك تذكرة على ديسكورد ونتواصل معك.', 'product.order': 'اطلب الآن',
    'err.orders_disabled': 'الطلبات متوقفة حاليًا.', 'page.back': 'الرئيسية',
    'sell.title': 'نشتري منكم', 'sell.intro': 'هذي المواد اللي نشتريها منكم. الأسعار مكتوبة تحت كل عنصر.', 'sell.empty': 'ما في قائمة شراء حاليًا.',
    'sell.price': 'نشتريه بـ', 'sell.cta': 'تواصل معنا على ديسكورد للبيع',
    'acc.title': 'حسابي', 'acc.login': 'تسجيل الدخول', 'acc.register': 'حساب جديد', 'acc.username': 'اسم المستخدم (حروف إنجليزي وأرقام)', 'acc.password': 'كلمة السر',
    'acc.display': 'الاسم الظاهر', 'acc.discord': 'حساب ديسكورد', 'acc.loginBtn': 'دخول', 'acc.registerBtn': 'أنشئ حسابي', 'acc.busy': 'لحظة…',
    'acc.hint': 'كلمة السر 8 أحرف على الأقل وفيها حروف وأرقام.', 'acc.hello': 'أهلًا', 'acc.logout': 'تسجيل الخروج', 'acc.profile': 'بياناتي', 'acc.save': 'حفظ',
    'acc.saved': 'انحفظ.', 'acc.pw': 'تغيير كلمة السر', 'acc.pwCur': 'كلمة السر الحالية', 'acc.pwNew': 'كلمة السر الجديدة', 'acc.pwDone': 'تغيّرت كلمة السر.',
    'acc.orders': 'طلباتي', 'acc.offers': 'عروض البيع تبعي', 'acc.none': 'ما في شي لسا.', 'acc.need': 'لازم تسجّل دخول عشان تكمل.', 'acc.needBtn': 'سجّل دخول أو أنشئ حساب',
    'acc.menu': 'دخول', 'st.new': 'جديد', 'st.processing': 'قيد المعالجة', 'st.done': 'تم', 'st.cancelled': 'ملغي',
    'err.login_required': 'لازم تسجّل دخول أولًا.', 'err.username_taken': 'اسم المستخدم مأخوذ، جرّب غيره.', 'err.invalid_username': 'اسم المستخدم: 3 إلى 24 حرف إنجليزي أو رقم أو _',
    'err.account_disabled': 'حسابك موقوف. تواصل معنا على ديسكورد.', 'err.captcha_required': 'أكّد إنك مش روبوت أولًا.', 'err.captcha_failed': 'فشل التحقق، جرّب مرة ثانية.', 'err.weak_account_password': 'كلمة السر ضعيفة: 8 أحرف على الأقل وفيها حروف وأرقام.',
    'guar.title': 'ضمان المتجر', 'guar.text': 'هدول ناس اشتروا من المتجر وتم التسليم. شاهد المقطع بنفسك.', 'guar.watch': 'شاهد المقطع', 'guar.close': 'إغلاق', 'guar.buyer': 'المشتري',
    'home.marquee': 'سكراب  •  صدق  •  أمانة  •  ثابتين',
    'shop.sellTitle': 'بدك تبيعنا؟', 'shop.sellText': 'نشتري منكم هالمواد. دخّل ديسكورد وكلّمنا وبنتفق على السعر.', 'shop.sellAll': 'شوف القائمة كاملة',
    'sf.title': 'بدك تبيعنا؟ عبّي هالنموذج', 'sf.item': 'شو بدك تبيع', 'sf.qty': 'الكمية', 'sf.price': 'السعر اللي بدك ياه', 'sf.seller': 'اسمك في اللعبة',
    'sf.discord': 'حساب ديسكورد', 'sf.note': 'ملاحظة (اختياري)', 'sf.submit': 'أرسل عرض البيع', 'sf.sending': 'جارٍ الإرسال…',
    'sf.success': 'وصل عرضك! بنراجعه وبنتواصل معك على ديسكورد.' },
  en: { 'order.title': 'Order this item', 'order.buyer': 'Your in-game name', 'order.discord': 'Discord handle', 'order.qty': 'Quantity', 'order.note': 'Note (optional)',
    'order.submit': 'Send order', 'order.sending': 'Sending…', 'order.success': "Order received! We'll open a Discord ticket and contact you.", 'product.order': 'Order now',
    'err.orders_disabled': 'Orders are currently paused.', 'page.back': 'Home',
    'sell.title': 'We Buy', 'sell.intro': 'These are the items we buy from you. The price is under each item.', 'sell.empty': 'No buy list right now.',
    'sell.price': 'We pay', 'sell.cta': 'Contact us on Discord to sell',
    'acc.title': 'My account', 'acc.login': 'Log in', 'acc.register': 'New account', 'acc.username': 'Username (letters, numbers)', 'acc.password': 'Password',
    'acc.display': 'Display name', 'acc.discord': 'Discord handle', 'acc.loginBtn': 'Log in', 'acc.registerBtn': 'Create my account', 'acc.busy': 'One moment…',
    'acc.hint': 'At least 8 characters with letters and numbers.', 'acc.hello': 'Hello', 'acc.logout': 'Log out', 'acc.profile': 'My details', 'acc.save': 'Save',
    'acc.saved': 'Saved.', 'acc.pw': 'Change password', 'acc.pwCur': 'Current password', 'acc.pwNew': 'New password', 'acc.pwDone': 'Password changed.',
    'acc.orders': 'My orders', 'acc.offers': 'My sell offers', 'acc.none': 'Nothing yet.', 'acc.need': 'You need to log in to continue.', 'acc.needBtn': 'Log in or create an account',
    'acc.menu': 'Log in', 'st.new': 'New', 'st.processing': 'Processing', 'st.done': 'Done', 'st.cancelled': 'Cancelled',
    'err.login_required': 'Please log in first.', 'err.username_taken': 'That username is taken.', 'err.invalid_username': 'Username: 3-24 letters, numbers or _',
    'err.account_disabled': 'Your account is suspended. Contact us on Discord.', 'err.captcha_required': 'Please confirm you are not a robot first.', 'err.captcha_failed': 'Verification failed, try again.', 'err.weak_account_password': 'Weak password: at least 8 characters with letters and numbers.',
    'guar.title': 'Shop guarantee', 'guar.text': 'Real buyers who got their order. Watch the clip yourself.', 'guar.watch': 'Watch clip', 'guar.close': 'Close', 'guar.buyer': 'Buyer',
    'home.marquee': 'SCRAP  •  HONOR  •  TRUST  •  UNSHAKEN',
    'shop.sellTitle': 'Want to sell to us?', 'shop.sellText': 'We buy these items. Join our Discord and we will agree on the price.', 'shop.sellAll': 'See the full list',
    'sf.title': 'Want to sell? Fill in this form', 'sf.item': 'What do you want to sell', 'sf.qty': 'Quantity', 'sf.price': 'Your asking price', 'sf.seller': 'Your in-game name',
    'sf.discord': 'Discord handle', 'sf.note': 'Note (optional)', 'sf.submit': 'Send sell offer', 'sf.sending': 'Sending…',
    'sf.success': 'Offer received! We will review it and contact you on Discord.' },
});
export const SECTION_DEFAULT = ['hero', 'about', 'crew', 'news', 'shop', 'cta'];
export const NAV_DEFAULT = ['home', 'news', 'gang', 'shop', 'sell', 'join'];
/* "a:1,b:0" -> [{key,on}] with every default key present exactly once */
export function parseOrder(str, defaults) {
  const out = [], seen = new Set();
  for (const part of String(str || '').split(',')) {
    const [k, f] = part.trim().split(':');
    if (defaults.includes(k) && !seen.has(k)) { seen.add(k); out.push({ key: k, on: f !== '0' }); }
  }
  for (const k of defaults) if (!seen.has(k)) out.push({ key: k, on: true });
  return out;
}
const cur = () => { const v = S(shared.settings, 'currency'); return v === '-' ? '' : (v || t('common.currency')); };
const lab = (st, key, fallback) => S(st, key) || fallback;

const RARITIES = ['common', 'uncommon', 'rare', 'epic', 'legendary'];
const rk = (r) => (RARITIES.includes(r) ? r : 'common');
const link = (href, attrs, ...kids) => h('a', { href, 'data-link': '', ...(attrs || {}) }, ...kids);
const catName = (p) => (getLang() === 'ar' ? p.category_name_ar : p.category_name_en) || p.category_name_en || p.category_name_ar;

/* ------------------------------------------------------------------ pieces */
function picture(src, alt, w, hgt) {
  const u = safeImg(src);
  return u ? h('img', { src: u, alt, loading: 'lazy', decoding: 'async', width: w, height: hgt }) : h('div', { class: 'img-fallback', 'aria-hidden': 'true' }, icon('skull'));
}

function sectionHead(title, intro, more) {
  return h('header', { class: 'section-head reveal' },
    h('div', null, h('h2', { class: 'section-title' }, title), intro ? h('p', { class: 'section-intro' }, intro) : null),
    more ? link(more.href, { class: 'more-link' }, more.text, icon('arrow', 'arrow')) : null);
}

function pageHead(title, intro) {
  return h('header', { class: 'page-head container' },
    h('h1', { class: 'page-title glitch', 'data-text': title }, title),
    intro ? h('p', { class: 'lead' }, intro) : null);
}

function newsCard(n) {
  const href = `/news/${n.id}`;
  return h('article', { class: 'card news-card reveal' },
    link(href, { class: 'card-media', tabindex: '-1', 'aria-hidden': 'true' }, picture(n.image, '', 1200, 630)),
    h('div', { class: 'card-body' },
      h('div', { class: 'meta' },
        n.pinned ? h('span', { class: 'tag tag-hot' }, t('news.pinned')) : null,
        h('time', { datetime: new Date(n.created_at * 1000).toISOString() }, fmtDate(n.created_at))),
      h('h3', { class: 'card-title' }, link(href, null, L(n, 'title'))),
      h('p', { class: 'card-text' }, L(n, 'summary')),
      link(href, { class: 'more-link' }, t('common.readMore'), icon('arrow', 'arrow'))));
}

function productCard(p) {
  const r = rk(p.rarity), href = `/shop/${p.slug}`, name = L(p, 'name');
  return h('article', { class: `card product-card rarity-${r} reveal` },
    link(href, { class: 'product-media', 'aria-label': name }, picture(p.image, name, 800, 600),
      h('span', { class: 'rarity-tag' }, t('rarity.' + r))),
    h('div', { class: 'card-body' },
      h('p', { class: 'eyebrow' }, catName(p)),
      h('h3', { class: 'card-title' }, link(href, null, name)),
      h('div', { class: 'price' }, icon('coin'), h('strong', null, fmtNum(p.price)), h('small', null, cur()))));
}

function memberCard(m) {
  const soc = safeUrl(m.social_url);
  return h('article', { class: 'card member-card reveal' },
    h('div', { class: 'member-photo' }, picture(m.image, m.name, 600, 720),
      h('span', { class: 'member-role' }, L(m, 'role'))),
    h('div', { class: 'card-body' },
      h('h3', { class: 'member-name' }, m.name),
      h('p', { class: 'card-text' }, L(m, 'bio')),
      soc ? h('a', { class: 'icon-link', href: soc, target: '_blank', rel: 'noopener noreferrer', 'aria-label': m.name + ' ' + t('common.newTab') }, icon('link')) : null));
}

function statBars(p) {
  const rows = [['power', p.stat_power], ['speed', p.stat_speed], ['range', p.stat_range], ['control', p.stat_control]];
  if (rows.every(([, v]) => !v)) return null;
  return h('div', { class: 'stats-box' },
    h('h2', { class: 'box-title' }, t('product.stats')),
    rows.map(([k, v], i) => h('div', { class: 'stat-row' },
      h('span', { class: 'stat-label' }, t('stat.' + k)),
      h('div', { class: 'bar', role: 'meter', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': v, 'aria-label': t('stat.' + k) },
        h('i', { style: { '--v': v + '%', '--i': i } })),
      h('span', { class: 'stat-num' }, v))));
}

const retryBox = (fn) => h('div', { class: 'container notice-box' }, h('p', null, t('err.load')),
  h('button', { class: 'btn btn-ghost', type: 'button', onclick: fn }, t('common.retry')));

/* ------------------------------------------------------------------- home */
function parseStat(v) {
  const m = /^(\D*)(\d[\d,]*)(.*)$/.exec(v || '');
  return m ? { pre: m[1], n: parseInt(m[2].replace(/,/g, ''), 10), post: m[3] } : null;
}

async function home() {
  const st = shared.settings;
  const [members, news, featured] = await Promise.all([
    api.get('/api/members'), api.get('/api/news?limit=3'), api.get('/api/products?featured=1&limit=4'),
  ]);
  let products = featured.items;
  if (products.length < 4) products = (await api.get('/api/products?limit=4&sort=rarity')).items;

  const heroImg = safeImg(S(st, 'hero_image'));
  const title = S(st, 'hero_title');
  const stats = [1, 2, 3].map((i) => ({ v: parseStat(S(st, `stat${i}_value`)), raw: S(st, `stat${i}_value`), label: S(st, `stat${i}_label`) }))
    .filter((s) => s.raw && s.label);
  const joinUrl = safeUrl(S(st, 'url_discord'));

  const hero = h('section', { class: 'hero' },
    heroImg ? h('div', { class: 'hero-bg', style: { backgroundImage: `url("${heroImg}")` } }) : null,
    h('div', { class: 'container hero-inner' },
      h('p', { class: 'kicker hero-in', style: { '--d': '60ms' } }, S(st, 'hero_kicker')),
      h('h1', { class: 'hero-title glitch hero-in', 'data-text': title, style: { '--d': '160ms' } }, title),
      h('p', { class: 'lead hero-in', style: { '--d': '280ms' } }, S(st, 'hero_subtitle')),
      h('div', { class: 'cta-row hero-in', style: { '--d': '400ms' } },
        link('/join', { class: 'btn btn-primary btn-lg' }, h('span', null, lab(st, 'btn_hero_join', t('home.cta.join'))), icon('arrow', 'arrow')),
        link('/shop', { class: 'btn btn-ghost btn-lg' }, h('span', null, lab(st, 'btn_hero_shop', t('home.cta.shop'))))),
      stats.length ? h('dl', { class: 'hero-stats hero-in', style: { '--d': '520ms' } }, stats.map((s) =>
        h('div', { class: 'hero-stat' },
          h('dd', { class: 'num', ...(s.v ? { 'data-count': s.v.n, 'data-pre': s.v.pre, 'data-post': s.v.post } : {}) }, s.raw),
          h('dt', null, s.label)))) : null),
    h('div', { class: 'scroll-hint', 'aria-hidden': 'true' }, h('span', null, t('home.scroll')), h('i')));

  const values = [1, 2, 3].filter((i) => S(st, `value${i}_title`)).map((i) =>
    h('li', { class: 'value-card reveal', style: { '--d': (i - 1) * 90 + 'ms' } },
      h('span', { class: 'value-num' }, '0' + i),
      h('h3', null, S(st, `value${i}_title`)), h('p', null, S(st, `value${i}_text`))));

  const about = h('section', { class: 'section container about', id: 'about' },
    h('div', { class: 'about-text reveal' },
      h('h2', { class: 'section-title' }, S(st, 'about_title')),
      h('p', { class: 'lead' }, S(st, 'about_text')),
      S(st, 'about_text2') ? h('p', null, S(st, 'about_text2')) : null),
    h('ul', { class: 'values' }, values));

  const crew = h('section', { class: 'section container' },
    sectionHead(t('home.crew.title'), S(st, 'gang_intro'), { href: '/gang', text: t('common.viewAll') }),
    h('div', { class: 'grid grid-members' }, members.items.slice(0, 6).map(memberCard)));

  const newsSec = news.items.length ? h('section', { class: 'section container' },
    sectionHead(t('home.news.title'), S(st, 'news_intro'), { href: '/news', text: t('common.viewAll') }),
    h('div', { class: 'grid grid-news' }, news.items.map(newsCard))) : null;

  const shopSec = products.length ? h('section', { class: 'section container' },
    sectionHead(t('home.shop.title'), S(st, 'shop_intro'), { href: '/shop', text: t('common.viewAll') }),
    h('div', { class: 'grid grid-products' }, products.map(productCard))) : null;

  const cta = h('section', { class: 'section container' }, h('div', { class: 'cta-banner reveal' },
    h('div', null, h('h2', { class: 'section-title' }, S(st, 'join_title')), h('p', null, S(st, 'join_text'))),
    h('div', { class: 'cta-row' },
      link('/join', { class: 'btn btn-primary btn-lg' }, h('span', null, lab(st, 'btn_hero_join', t('home.cta.join'))), icon('arrow', 'arrow')),
      joinUrl ? h('a', { class: 'btn btn-ghost btn-lg', href: joinUrl, target: '_blank', rel: 'noopener noreferrer' }, icon('discord'), h('span', null, lab(st, 'btn_discord', t('join.discordBtn')))) : null)));

  const mqOn = S(st, 'marquee_on') !== '0';
  const mqText = S(st, 'marquee_text') || t('home.marquee');
  const marquee = mqOn && mqText ? h('div', { class: 'marquee', 'aria-hidden': 'true' },
    h('div', { class: 'marquee-track' }, [0, 1].map(() => h('div', { class: 'marquee-set' }, Array.from({ length: 6 }, () => h('span', null, mqText, h('i', null, '✦'))))))) : null;
  return { home: true, title: S(st, 'site_tagline'), desc: S(st, 'seo_description'), node: h('div', null, ...parseOrder(S(st, 'home_sections'), SECTION_DEFAULT).filter((x) => x.on).flatMap((x) => (x.key === 'hero' ? [hero, marquee] : [({ about, crew, news: newsSec, shop: shopSec, cta })[x.key]])).filter(Boolean)) };
}

/* ------------------------------------------------------------------- news */
async function newsList() {
  const st = shared.settings;
  const PAGE = 9;
  const grid = h('div', { class: 'grid grid-news' });
  const more = h('button', { class: 'btn btn-ghost', type: 'button' }, t('news.loadMore'));
  const moreWrap = h('div', { class: 'center' }, more);
  let offset = 0;

  async function load() {
    more.disabled = true;
    try {
      const r = await api.get(`/api/news?limit=${PAGE}&offset=${offset}`);
      r.items.forEach((n) => grid.append(newsCard(n)));
      offset += r.items.length;
      moreWrap.hidden = offset >= r.total;
      if (!r.total) grid.replaceWith(h('p', { class: 'empty' }, t('news.empty')));
      window.dispatchEvent(new CustomEvent('scrap:content'));
    } finally { more.disabled = false; }
  }
  more.addEventListener('click', load);
  await load();
  return { title: t('news.title'), desc: S(st, 'news_intro'),
    node: h('div', null, pageHead(t('news.title'), S(st, 'news_intro')), h('section', { class: 'container section-tight' }, grid, moreWrap)) };
}

async function newsItem({ params }) {
  const n = await api.get(`/api/news/${params[0]}`);
  const body = (L(n, 'body') || L(n, 'summary')).split(/\n{2,}/).filter(Boolean);
  const others = (await api.get('/api/news?limit=4')).items.filter((x) => x.id !== n.id).slice(0, 3);
  const img = safeImg(n.image);
  const node = h('div', null,
    h('article', { class: 'container article' },
      link('/news', { class: 'back-link' }, icon('arrow', 'arrow arrow-back'), t('news.back')),
      h('div', { class: 'meta' }, n.pinned ? h('span', { class: 'tag tag-hot' }, t('news.pinned')) : null,
        h('time', { datetime: new Date(n.created_at * 1000).toISOString() }, fmtDate(n.created_at))),
      h('h1', { class: 'page-title' }, L(n, 'title')),
      img ? h('figure', { class: 'article-cover' }, h('img', { src: img, alt: '', width: 1200, height: 630, decoding: 'async' })) : null,
      h('div', { class: 'prose' }, body.map((p) => h('p', null, p)))),
    others.length ? h('section', { class: 'section container' }, sectionHead(t('news.more')), h('div', { class: 'grid grid-news' }, others.map(newsCard))) : null);
  return { title: L(n, 'title'), desc: L(n, 'summary'), node };
}

/* -------------------------------------------------------------------- gang */
async function gang() {
  const st = shared.settings;
  const r = await api.get('/api/members');
  return { title: t('gang.title'), desc: S(st, 'gang_intro'),
    node: h('div', null, pageHead(t('gang.title'), S(st, 'gang_intro')),
      h('section', { class: 'container section-tight' },
        r.items.length ? h('div', { class: 'grid grid-members' }, r.items.map(memberCard)) : h('p', { class: 'empty' }, t('gang.empty')))) };
}

/* -------------------------------------------------------------------- shop */
async function shop({ url }) {
  const st = shared.settings;
  if (S(st, 'shop_soon') === '1') {
    const msg = S(st, 'shop_soon_text') || t('shop.soon');
    return { title: t('shop.title'), desc: msg,
      node: h('div', null, pageHead(t('shop.title'), ''),
        h('section', { class: 'container section' }, h('div', { class: 'empty', style: 'text-align:center;padding:64px 16px' },
          h('h2', null, msg)))) };
  }
  const state = {
    category: url.searchParams.get('category') || '', q: url.searchParams.get('q') || '',
    sort: url.searchParams.get('sort') || 'new', rarity: url.searchParams.get('rarity') || '',
  };
  const grid = h('div', { class: 'grid grid-products', 'aria-live': 'polite' });
  const count = h('p', { class: 'count' });
  let seq = 0;

  const syncUrl = () => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(state)) if (v && !(k === 'sort' && v === 'new')) p.set(k, v);
    history.replaceState(history.state, '', location.pathname + (p.toString() ? '?' + p : ''));
  };

  async function refresh() {
    const my = ++seq;
    const p = new URLSearchParams({ limit: '60', sort: state.sort });
    if (state.category) p.set('category', state.category);
    if (state.rarity) p.set('rarity', state.rarity);
    if (state.q) p.set('q', state.q);
    grid.classList.add('is-busy');
    try {
      const r = await api.get('/api/products?' + p);
      if (my !== seq) return;
      grid.replaceChildren(...(r.items.length ? r.items.map(productCard) : [h('p', { class: 'empty' }, t('shop.empty'))]));
      count.textContent = t('shop.count', { n: fmtNum(r.total) });
      window.dispatchEvent(new CustomEvent('scrap:content'));
    } catch (e) {
      if (my === seq) grid.replaceChildren(retryBox(refresh));
    } finally { if (my === seq) grid.classList.remove('is-busy'); }
  }

  const chips = h('div', { class: 'chips', role: 'group', 'aria-label': t('shop.categories') });
  const renderChips = () => {
    const items = [{ slug: '', label: t('shop.all'), icon: 'bolt' }, ...shared.categories.map((c) => ({ slug: c.slug, label: L(c, 'name'), icon: c.icon }))];
    chips.replaceChildren(...items.map((c) => h('button', {
      class: 'chip' + (state.category === c.slug ? ' is-active' : ''), type: 'button', 'aria-pressed': String(state.category === c.slug),
      onclick: () => { state.category = c.slug; renderChips(); syncUrl(); refresh(); },
    }, icon(c.icon), h('span', null, c.label))));
  };
  renderChips();

  let timer;
  const search = h('input', { class: 'input', type: 'search', value: state.q, maxlength: 60, placeholder: t('shop.search'), 'aria-label': t('shop.search'),
    oninput: (e) => { clearTimeout(timer); timer = setTimeout(() => { state.q = e.target.value.trim(); syncUrl(); refresh(); }, 250); } });
  search.value = state.q;
  const sel = (label, key, opts) => h('label', { class: 'select-wrap' }, h('span', { class: 'sr-only' }, label),
    h('select', { class: 'input', onchange: (e) => { state[key] = e.target.value; syncUrl(); refresh(); } },
      opts.map(([v, l]) => h('option', { value: v, selected: state[key] === v }, l))));

  const toolbar = h('div', { class: 'toolbar' },
    h('div', { class: 'search-wrap' }, icon('search'), search),
    sel(t('shop.rarityAll'), 'rarity', [['', t('shop.rarityAll')], ...RARITIES.map((r) => [r, t('rarity.' + r)])]),
    sel(t('shop.sort'), 'sort', ['new', 'price_asc', 'price_desc', 'rarity', 'name'].map((s) => [s, t('shop.sort.' + s)])));

  await refresh();
  const sellBox = await sellPromo();
  const guarBox = await guaranteeBox();
  return { title: t('shop.title'), desc: S(st, 'shop_intro'),
    node: h('div', null, pageHead(t('shop.title'), S(st, 'shop_intro')),
      h('section', { class: 'container section-tight' }, toolbar, chips,
        h('div', { class: 'shop-meta' }, count, h('p', { class: 'fineprint' }, t('shop.notice'))), grid),
      guarBox, sellBox) };
}

/* guarantee wall: real buyers with a proof clip (admin-managed) */
function openClip(url, title) {
  const media = embedFor(url);
  if (!media) { const u = safeUrl(url); if (u) window.open(u, '_blank', 'noopener'); return; }
  const prev = document.activeElement;
  const close = () => { veil.remove(); document.removeEventListener('keydown', onKey); document.body.classList.remove('no-scroll'); if (prev && prev.focus) prev.focus(); };
  const onKey = (e) => { if (e.key === 'Escape') close(); };
  const btn = h('button', { class: 'clip-close', type: 'button', 'aria-label': t('guar.close'), onclick: close }, '×');
  const veil = h('div', { class: 'clip-veil', role: 'dialog', 'aria-modal': 'true', 'aria-label': title, onclick: (e) => { if (e.target === veil) close(); } },
    h('div', { class: 'clip-box' }, btn, h('div', { class: 'clip-frame' }, media)));
  document.body.append(veil); document.body.classList.add('no-scroll'); document.addEventListener('keydown', onKey); btn.focus();
}

async function guaranteeBox() {
  const st = shared.settings;
  let items = [];
  try { items = (await api.get('/api/guarantees')).items || []; } catch (e) { items = []; }
  if (!items.length) return null;
  const card = (g) => {
    const img = safeImg(g.image), has = !!(g.video_url && (embedFor(g.video_url) || safeUrl(g.video_url)));
    const item = L(g, 'item'), note = L(g, 'note');
    const thumb = h('div', { class: 'guar-thumb' + (img ? '' : ' no-img') }, img ? h('img', { src: img, alt: '', loading: 'lazy' }) : null,
      has ? h('span', { class: 'guar-play', 'aria-hidden': 'true' }, '▶') : null);
    const inner = [thumb, h('div', { class: 'guar-body' }, h('strong', { class: 'guar-buyer' }, g.buyer), item ? h('span', { class: 'guar-item' }, item) : null,
      note ? h('p', { class: 'muted guar-note' }, note) : null, has ? h('span', { class: 'guar-watch' }, t('guar.watch')) : null)];
    return has ? h('button', { class: 'guar-card', type: 'button', onclick: () => openClip(g.video_url, g.buyer) }, inner) : h('div', { class: 'guar-card is-static' }, inner);
  };
  return h('section', { class: 'container section-tight', id: 'guarantee' }, h('div', { class: 'panel' },
    h('h2', { class: 'box-title' }, S(st, 'guarantee_title') || t('guar.title')),
    h('p', { class: 'muted' }, S(st, 'guarantee_text') || t('guar.text')),
    h('div', { class: 'guar-grid' }, items.map(card))));
}

/* "sell to us" box at the bottom of the shop: the buy list + a Discord button */
async function sellPromo() {
  const st = shared.settings;
  const dc = safeUrl(S(st, 'url_discord'));
  let items = [];
  try { items = (await api.get('/api/buylist')).items || []; } catch (e) { items = []; }
  if (!items.length) return null;
  return h('section', { class: 'container section-tight' }, h('div', { class: 'panel sell-promo' },
    h('h2', { class: 'box-title' }, S(st, 'sell_box_title') || t('shop.sellTitle')),
    h('p', { class: 'muted' }, S(st, 'sell_box_text') || t('shop.sellText')),
    h('ul', { class: 'sell-chips' }, items.slice(0, 12).map((b) => h('li', null, h('span', null, L(b, 'name'))))),
    h('div', { class: 'cta-row' },
      dc ? h('a', { class: 'btn btn-primary', href: dc, target: '_blank', rel: 'noopener noreferrer' }, icon('discord'), h('span', null, t('sell.cta'))) : null,
      link('/sell', { class: 'btn btn-ghost' }, h('span', null, t('shop.sellAll'))))));
}

/* -------------------------------------------------------------------- account */
async function account({ url }) {
  const next = url.searchParams.get('next') || '';
  const st = (x) => h('span', { class: 'pill st-' + x }, t('st.' + x));
  const field = (id, label, input) => h('div', { class: 'field' }, h('label', { for: id }, label), input);
  const msg = () => h('p', { class: 'form-error', role: 'alert', hidden: true });
  const show = (el, text, ok) => { el.textContent = text; el.hidden = false; el.classList.toggle('is-ok', !!ok); };

  if (!shared.account) {
    const mk = (kind) => {
      const err = msg(), reg = kind === 'register';
      const btn = h('button', { class: 'btn btn-primary btn-lg', type: 'submit' }, h('span', null, t(reg ? 'acc.registerBtn' : 'acc.loginBtn')));
      const cap = captcha();
      const form = h('form', { class: 'panel auth-form', novalidate: true, hidden: reg },
        field(kind + '-u', t('acc.username'), h('input', { class: 'input', id: kind + '-u', name: 'username', required: true, maxlength: 24, autocomplete: 'username', autocapitalize: 'none', spellcheck: 'false', dir: 'ltr' })),
        reg ? field('r-d', t('acc.display'), h('input', { class: 'input', id: 'r-d', name: 'display', maxlength: 40, autocomplete: 'nickname' })) : null,
        reg ? field('r-dc', t('acc.discord'), h('input', { class: 'input', id: 'r-dc', name: 'discord', maxlength: 60, autocomplete: 'off' })) : null,
        field(kind + '-p', t('acc.password'), h('input', { class: 'input', id: kind + '-p', name: 'password', type: 'password', required: true, maxlength: 200, autocomplete: reg ? 'new-password' : 'current-password', dir: 'ltr' })),
        reg ? h('p', { class: 'fineprint' }, t('acc.hint')) : null,
        h('div', { class: 'hp', 'aria-hidden': 'true' }, h('label', null, 'Website', h('input', { name: 'website', tabindex: '-1', autocomplete: 'off' }))),
        cap.box, err, btn);
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(form));
        if (!d.username || !d.password) { show(err, t('err.required_field')); return; }
        if (shared.turnstile && !cap.state.token) { show(err, t('err.captcha_required')); return; }
        d.cf_token = cap.state.token;
        err.hidden = true; btn.disabled = true; btn.firstChild.textContent = t('acc.busy');
        try {
          const r = await api.post('/api/account/' + kind, d);
          setAccount(r.account);
          goto(next.startsWith('/') && !next.startsWith('//') ? next : '/account');
        } catch (ex) { show(err, errorText(ex)); cap.state.reset(); btn.disabled = false; btn.firstChild.textContent = t(reg ? 'acc.registerBtn' : 'acc.loginBtn'); }
      });
      return form;
    };
    const fLogin = mk('login'), fReg = mk('register');
    const tabs = h('div', { class: 'chips', role: 'tablist' });
    const pick = (reg) => { fLogin.hidden = reg; fReg.hidden = !reg; tabs.querySelectorAll('.chip').forEach((b, i) => { b.classList.toggle('is-active', (i === 1) === reg); b.setAttribute('aria-selected', String((i === 1) === reg)); }); };
    tabs.append(h('button', { class: 'chip is-active', type: 'button', role: 'tab', 'aria-selected': 'true', onclick: () => pick(false) }, h('span', null, t('acc.login'))),
      h('button', { class: 'chip', type: 'button', role: 'tab', 'aria-selected': 'false', onclick: () => pick(true) }, h('span', null, t('acc.register'))));
    return { title: t('acc.title'), node: h('div', null, pageHead(t('acc.title'), next ? t('acc.need') : ''),
      h('section', { class: 'container section-tight' }, h('div', { style: 'max-width:520px' }, tabs, fLogin, fReg))) };
  }

  const a = shared.account;
  let mine = { orders: [], offers: [] };
  try { mine = await api.get('/api/account/mine', { fresh: true }); } catch (e) { /* shown empty */ }
  const perr = msg(), pok = msg(), wok = msg(), werr = msg();
  const prof = h('form', { class: 'panel', novalidate: true },
    h('h2', { class: 'box-title' }, t('acc.profile')),
    field('a-d', t('acc.display'), h('input', { class: 'input', id: 'a-d', name: 'display', maxlength: 40, value: a.display })),
    field('a-dc', t('acc.discord'), h('input', { class: 'input', id: 'a-dc', name: 'discord', maxlength: 60, value: a.discord })),
    h('div', { class: 'cta-row' }, h('button', { class: 'btn btn-primary', type: 'submit' }, h('span', null, t('acc.save')))), perr, pok);
  prof.addEventListener('submit', async (e) => {
    e.preventDefault(); perr.hidden = pok.hidden = true;
    try { const r = await api.put('/api/account/profile', Object.fromEntries(new FormData(prof))); setAccount({ ...shared.account, ...r.account }); show(pok, t('acc.saved'), true); }
    catch (ex) { show(perr, errorText(ex)); }
  });
  const pw = h('form', { class: 'panel', novalidate: true },
    h('h2', { class: 'box-title' }, t('acc.pw')),
    field('pw-c', t('acc.pwCur'), h('input', { class: 'input', id: 'pw-c', name: 'current', type: 'password', maxlength: 200, autocomplete: 'current-password', dir: 'ltr' })),
    field('pw-n', t('acc.pwNew'), h('input', { class: 'input', id: 'pw-n', name: 'password', type: 'password', maxlength: 200, autocomplete: 'new-password', dir: 'ltr' })),
    h('p', { class: 'fineprint' }, t('acc.hint')),
    h('div', { class: 'cta-row' }, h('button', { class: 'btn btn-ghost', type: 'submit' }, h('span', null, t('acc.pw')))), werr, wok);
  pw.addEventListener('submit', async (e) => {
    e.preventDefault(); werr.hidden = wok.hidden = true;
    try { await api.put('/api/account/password', Object.fromEntries(new FormData(pw))); pw.reset(); show(wok, t('acc.pwDone'), true); }
    catch (ex) { show(werr, errorText(ex)); }
  });
  const list = (rows, name) => rows.length ? h('ul', { class: 'my-list' }, rows.map((r) => h('li', null,
    h('span', null, `#${r.id} · ${name(r)}`), h('small', null, fmtDate(r.created_at)), st(r.status)))) : h('p', { class: 'muted' }, t('acc.none'));
  const out = h('button', { class: 'btn btn-ghost', type: 'button', onclick: async () => { try { await api.post('/api/account/logout', {}); } catch (e) { /* cookie cleared anyway */ } setAccount(null); goto('/account'); } }, h('span', null, t('acc.logout')));
  return { title: t('acc.title'), node: h('div', null, pageHead(`${t('acc.hello')} ${a.display}`, '@' + a.username),
    h('section', { class: 'container section-tight account-grid' }, prof, pw,
      h('div', { class: 'panel' }, h('h2', { class: 'box-title' }, t('acc.orders')), list(mine.orders, (r) => `${getLang() === 'ar' ? (r.product_name_ar || r.product_name_en) : (r.product_name_en || r.product_name_ar)} × ${r.qty}`)),
      h('div', { class: 'panel' }, h('h2', { class: 'box-title' }, t('acc.offers')), list(mine.offers, (r) => `${r.item} × ${r.qty}`)),
      h('div', { class: 'cta-row' }, out))) };
}

/* -------------------------------------------------------------------- sell (we buy) */
async function sell() {
  const st = shared.settings;
  const grid = h('div', { class: 'grid grid-products' });
  try {
    const r = await api.get('/api/buylist');
    grid.replaceChildren(...(r.items.length ? r.items.map((b) => h('article', { class: 'card product-card reveal' },
      h('div', { class: 'product-media' }, picture(b.image, L(b, 'name'), 800, 600)),
      h('div', { class: 'card-body' },
        h('h3', { class: 'card-title' }, L(b, 'name')),
        L(b, 'note') ? h('p', { class: 'fineprint' }, L(b, 'note')) : null,
        h('div', { class: 'price' }, icon('coin'), h('strong', null, fmtNum(b.price)), h('small', null, cur()))))) : [h('p', { class: 'empty' }, t('sell.empty'))]));
  } catch (e) { grid.replaceChildren(retryBox(() => route())); }
  const dc = safeUrl(S(st, 'url_discord'));
  const names = [...new Set(Array.from(grid.querySelectorAll('.card-title'), (n) => n.textContent))];
  const err = h('p', { class: 'form-error', role: 'alert', hidden: true });
  const btn = h('button', { class: 'btn btn-primary btn-lg', type: 'submit' }, h('span', null, t('sf.submit')));
  const f = (id, label, input) => h('div', { class: 'field' }, h('label', { for: id }, label), input);
  const form = h('form', { class: 'order-panel panel', novalidate: true },
    h('h2', { class: 'box-title' }, t('sf.title')),
    f('sf-item', t('sf.item'), h('input', { class: 'input', id: 'sf-item', name: 'item', required: true, minlength: 2, maxlength: 100, list: 'sf-names', autocomplete: 'off' })),
    h('datalist', { id: 'sf-names' }, names.map((n) => h('option', { value: n }))),
    f('sf-qty', t('sf.qty'), h('input', { class: 'input', id: 'sf-qty', name: 'qty', type: 'number', min: 1, max: 9999, value: 1 })),
    f('sf-price', t('sf.price') + (cur() ? ' (' + cur() + ')' : ''), h('input', { class: 'input', id: 'sf-price', name: 'price', type: 'number', min: 0, max: 100000000, value: 0, inputmode: 'numeric' })),
    f('sf-seller', t('sf.seller'), h('input', { class: 'input', id: 'sf-seller', name: 'seller', required: true, minlength: 2, maxlength: 60, autocomplete: 'nickname', value: shared.account ? shared.account.display : '' })),
    f('sf-dc', t('sf.discord'), h('input', { class: 'input', id: 'sf-dc', name: 'discord', maxlength: 60, autocomplete: 'off', value: shared.account ? shared.account.discord : '' })),
    f('sf-note', t('sf.note'), h('textarea', { class: 'input', id: 'sf-note', name: 'note', rows: 3, maxlength: 500 })),
    h('div', { class: 'hp', 'aria-hidden': 'true' }, h('label', null, 'Website', h('input', { name: 'website', tabindex: '-1', autocomplete: 'off' }))),
    err, btn);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(form));
    if (!d.item || d.item.trim().length < 2) { err.textContent = t('err.required_field'); err.hidden = false; form.item.focus(); return; }
    if (!d.seller || d.seller.trim().length < 2) { err.textContent = t('err.required_field'); err.hidden = false; form.seller.focus(); return; }
    err.hidden = true; btn.disabled = true; btn.firstChild.textContent = t('sf.sending');
    try {
      await api.post('/api/sell-offers', { ...d, lang: getLang() });
      form.replaceWith(h('div', { class: 'panel success', role: 'status' }, icon('check'), h('p', null, t('sf.success'))));
    } catch (ex) { err.textContent = errorText(ex); err.hidden = false; btn.disabled = false; btn.firstChild.textContent = t('sf.submit'); }
  });
  return { title: t('sell.title'), desc: S(st, 'sell_intro') || t('sell.intro'),
    node: h('div', null, pageHead(S(st, 'nav_sell') || t('sell.title'), S(st, 'sell_intro') || t('sell.intro')),
      h('section', { class: 'container section-tight' }, grid,
        h('div', { style: 'margin-top:2rem;max-width:640px' }, shared.loginRequired && !shared.account ? loginGate() : form),
        dc ? h('div', { class: 'cta-row', style: 'margin-top:1.5rem' }, h('a', { class: 'btn btn-primary btn-lg', href: dc, target: '_blank', rel: 'noopener noreferrer' }, h('span', null, t('sell.cta')))) : null)) };
}

function orderBlock(p) {
  const st = shared.settings;
  if (shared.loginRequired && !shared.account) return loginGate();
  if (S(st, 'orders_enabled') === '0') return h('div', { class: 'cta-row' }, link('/join', { class: 'btn btn-primary btn-lg' }, h('span', null, t('product.get')), icon('arrow', 'arrow')));
  const err = h('p', { class: 'form-error', role: 'alert', hidden: true });
  const btn = h('button', { class: 'btn btn-primary btn-lg', type: 'submit' }, h('span', null, t('order.submit')));
  const f = (id, label, input) => h('div', { class: 'field' }, h('label', { for: id }, label), input);
  const form = h('form', { class: 'order-panel panel', novalidate: true, hidden: true },
    h('h2', { class: 'box-title' }, t('order.title')),
    f('o-buyer', t('order.buyer'), h('input', { class: 'input', id: 'o-buyer', name: 'buyer', required: true, minlength: 2, maxlength: 60, autocomplete: 'nickname', value: shared.account ? shared.account.display : '' })),
    f('o-dc', t('order.discord'), h('input', { class: 'input', id: 'o-dc', name: 'discord', maxlength: 60, autocomplete: 'off', value: shared.account ? shared.account.discord : '' })),
    f('o-qty', t('order.qty'), h('input', { class: 'input', id: 'o-qty', name: 'qty', type: 'number', min: 1, max: 99, value: 1 })),
    f('o-note', t('order.note'), h('textarea', { class: 'input', id: 'o-note', name: 'note', rows: 3, maxlength: 500 })),
    h('div', { class: 'hp', 'aria-hidden': 'true' }, h('label', null, 'Website', h('input', { name: 'website', tabindex: '-1', autocomplete: 'off' }))),
    err, btn);
  const open = h('button', { class: 'btn btn-primary btn-lg', type: 'button', onclick: () => { form.hidden = !form.hidden; if (!form.hidden) form.buyer.focus(); } },
    h('span', null, lab(st, 'btn_order', t('product.order'))), icon('arrow', 'arrow'));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(form));
    if (!d.buyer || d.buyer.trim().length < 2) { err.textContent = t('err.required_field'); err.hidden = false; form.buyer.focus(); return; }
    err.hidden = true; btn.disabled = true; btn.firstChild.textContent = t('order.sending');
    try {
      await api.post('/api/orders', { ...d, product: p.slug, lang: getLang() });
      const url = safeUrl(S(st, 'url_discord'));
      form.replaceWith(h('div', { class: 'panel success', role: 'status' }, icon('check'), h('p', null, S(st, 'shop_confirm_text') || t('order.success')),
        url ? h('a', { class: 'btn btn-ghost', href: url, target: '_blank', rel: 'noopener noreferrer' }, icon('discord'), h('span', null, lab(st, 'btn_discord', t('join.discordBtn')))) : null));
    } catch (ex) { err.textContent = errorText(ex); err.hidden = false; btn.disabled = false; btn.firstChild.textContent = t('order.submit'); }
  });
  return h('div', { class: 'order-block' }, h('div', { class: 'cta-row' }, open), form);
}

async function product({ params }) {
  const { item: p, related } = await api.get(`/api/products/${params[0]}`);
  const r = rk(p.rarity), name = L(p, 'name'), img = safeImg(p.image);
  const node = h('div', null, h('article', { class: `container product-page rarity-${r}` },
    h('div', { class: 'product-visual reveal' },
      img ? h('img', { src: img, alt: name, width: 800, height: 600, decoding: 'async' }) : h('div', { class: 'img-fallback' }, icon('skull')),
      h('span', { class: 'rarity-tag' }, t('rarity.' + r))),
    h('div', { class: 'product-info' },
      link('/shop', { class: 'back-link' }, icon('arrow', 'arrow arrow-back'), t('product.back')),
      h('p', { class: 'eyebrow' }, link('/shop?category=' + encodeURIComponent(p.category_slug), null, catName(p))),
      h('h1', { class: 'page-title' }, name),
      h('p', { class: 'virtual' }, t('product.virtual')),
      h('div', { class: 'price price-lg' }, icon('coin'), h('strong', null, fmtNum(p.price)), h('small', null, cur())),
      h('p', { class: 'lead' }, L(p, 'desc')),
      statBars(p),
      orderBlock(p),
      h('dl', { class: 'facts' },
        h('div', null, h('dt', null, t('product.category')), h('dd', null, catName(p))),
        h('div', null, h('dt', null, t('product.rarity')), h('dd', { class: 'rarity-text' }, t('rarity.' + r)))))),
    related.length ? h('section', { class: 'section container' }, sectionHead(t('product.related')), h('div', { class: 'grid grid-products' }, related.map(productCard))) : null);
  return { title: name, desc: L(p, 'desc'), node };
}

/* -------------------------------------------------------------------- join */
async function join() {
  const st = shared.settings;
  const discordUrl = safeUrl(S(st, 'url_discord'));
  const err = h('p', { class: 'form-error', role: 'alert', hidden: true });
  const btn = h('button', { class: 'btn btn-primary btn-lg', type: 'submit' }, h('span', null, t('join.submit')));
  const field = (id, label, input, hint) => h('div', { class: 'field' }, h('label', { for: id }, label), input, hint ? h('small', null, hint) : null);
  const form = h('form', { class: 'form panel', novalidate: true },
    field('f-tag', t('join.gamertag'), h('input', { class: 'input', id: 'f-tag', name: 'gamertag', required: true, minlength: 2, maxlength: 40, autocomplete: 'nickname' }), t('join.hint.gamertag')),
    field('f-dc', t('join.discord'), h('input', { class: 'input', id: 'f-dc', name: 'discord', maxlength: 60, autocomplete: 'off' })),
    field('f-msg', t('join.message'), h('textarea', { class: 'input', id: 'f-msg', name: 'message', rows: 5, maxlength: 1000 })),
    h('div', { class: 'hp', 'aria-hidden': 'true' }, h('label', null, 'Website', h('input', { name: 'website', tabindex: '-1', autocomplete: 'off' }))),
    err, btn);
  const wrap = h('div', { class: 'join-grid' }, form, h('aside', { class: 'panel join-side' },
    h('h2', { class: 'box-title' }, S(st, 'join_title')), h('p', null, S(st, 'join_text')),
    discordUrl ? h('div', null, h('p', { class: 'or' }, t('join.or')),
      h('a', { class: 'btn btn-ghost', href: discordUrl, target: '_blank', rel: 'noopener noreferrer' }, icon('discord'), h('span', null, t('join.discordBtn')))) : null));

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(form));
    if (!d.gamertag || d.gamertag.trim().length < 2) { err.textContent = t('err.required_field'); err.hidden = false; form.gamertag.focus(); return; }
    err.hidden = true; btn.disabled = true; btn.firstChild.textContent = t('join.sending');
    try {
      await api.post('/api/join', { ...d, lang: getLang() });
      form.replaceWith(h('div', { class: 'panel success', role: 'status' }, icon('check'), h('p', null, t('join.success'))));
    } catch (ex) {
      err.textContent = errorText(ex); err.hidden = false; btn.disabled = false; btn.firstChild.textContent = t('join.submit');
    }
  });
  return { title: t('nav.join'), desc: S(st, 'join_text'), node: h('div', null, pageHead(t('join.title'), t('join.lead')), h('section', { class: 'container section-tight' }, wrap)) };
}

/* -------------------------------------------------------------- custom pages */
function embedFor(url) {
  let m;
  if ((m = /^https:\/\/(?:www\.)?youtube\.com\/watch\?v=([\w-]{6,20})/.exec(url)) || (m = /^https:\/\/youtu\.be\/([\w-]{6,20})/.exec(url)) || (m = /^https:\/\/(?:www\.)?youtube\.com\/embed\/([\w-]{6,20})/.exec(url)))
    return h('iframe', { src: `https://www.youtube-nocookie.com/embed/${m[1]}`, loading: 'lazy', allowfullscreen: true, title: 'video', referrerpolicy: 'strict-origin-when-cross-origin' });
  if ((m = /^https:\/\/(?:player\.)?vimeo\.com\/(?:video\/)?(\d+)/.exec(url))) return h('iframe', { src: `https://player.vimeo.com/video/${m[1]}`, loading: 'lazy', allowfullscreen: true, title: 'video' });
  if (/\.(mp4|webm)$/i.test(url)) return h('video', { src: url, controls: true, preload: 'metadata' });
  return null;
}

function renderBody(text) {
  return String(text || '').split(/\n{2,}/).map((b) => b.trim()).filter(Boolean).map((b) => {
    let m;
    if ((m = /^##\s+(.+)$/.exec(b))) return h('h2', null, m[1]);
    if ((m = /^!\[([^\]]*)\]\(([^)\s]+)\)$/.exec(b)) && safeImg(m[2])) return h('figure', { class: 'article-cover' }, h('img', { src: m[2], alt: m[1], loading: 'lazy' }));
    if ((m = /^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/.exec(b)) && safeUrl(m[2])) return h('p', null, h('a', { href: m[2], target: '_blank', rel: 'noopener noreferrer' }, m[1]));
    return h('p', null, b);
  });
}

async function customPage({ params }) {
  const p = await api.get(`/api/pages/${params[0]}`);
  const img = safeImg(p.image), video = p.video_url ? embedFor(p.video_url) : null;
  const body = L(p, 'body');
  return { title: L(p, 'title'), desc: body.replace(/\s+/g, ' ').slice(0, 160),
    node: h('div', null, h('article', { class: 'container article' },
      link('/', { class: 'back-link' }, icon('arrow', 'arrow arrow-back'), t('page.back')),
      h('h1', { class: 'page-title' }, L(p, 'title')),
      img ? h('figure', { class: 'article-cover' }, h('img', { src: img, alt: '', decoding: 'async' })) : null,
      video ? h('div', { class: 'video-frame' }, video) : null,
      h('div', { class: 'prose' }, renderBody(body)))) };
}

/* --------------------------------------------------------------------- 404 */
export function notFound() {
  return { status: 404, title: t('e404.title'), node: h('section', { class: 'container notfound' },
    h('p', { class: 'code' }, '404'), h('h1', { class: 'page-title' }, t('e404.title')), h('p', { class: 'lead' }, t('e404.text')),
    link('/', { class: 'btn btn-primary btn-lg' }, h('span', null, t('e404.home')), icon('arrow', 'arrow'))) };
}

/* ------------------------------------------------------------------ router */
const ROUTES = [
  [/^\/$/, home, '/'], [/^\/news$/, newsList, '/news'], [/^\/news\/(\d+)$/, newsItem, '/news'],
  [/^\/gang$/, gang, '/gang'], [/^\/shop$/, shop, '/shop'], [/^\/sell$/, sell, '/sell'], [/^\/account$/, account, '/account'], [/^\/shop\/([a-z0-9-]+)$/, product, '/shop'],
  [/^\/join$/, join, '/join'], [/^\/p\/([a-z0-9-]+)$/, customPage, '/p'],
];

export function match(path) {
  const clean = path.length > 1 ? path.replace(/\/+$/, '') : path;
  for (const [rx, view, nav] of ROUTES) {
    const m = rx.exec(clean);
    if (m) return { view, nav, params: m.slice(1) };
  }
  return null;
}
