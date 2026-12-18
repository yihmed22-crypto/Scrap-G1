/* SCRAP admin panel (bilingual). Schema-driven CRUD for news, members, products, categories. */
import { h, $, clear, icon, safeImg } from '/assets/js/util.js';
import { t, L, addStrings, getLang, setLang, onLangChange, initLang, errorText, fmtDate, fmtNum } from '/assets/js/i18n.js';

/* ------------------------------------------------------------------ strings */
const A = {
  'a.login': ['تسجيل دخول المسؤول', 'Admin sign in'], 'a.username': ['اسم المستخدم', 'Username'], 'a.password': ['كلمة المرور', 'Password'],
  'a.signin': ['دخول', 'Sign in'], 'a.signout': ['تسجيل الخروج', 'Sign out'], 'a.viewsite': ['عرض الموقع', 'View site'],
  'a.dashboard': ['لوحة المعلومات', 'Dashboard'], 'a.news': ['الأخبار', 'News'], 'a.members': ['أعضاء العصابة', 'Members'],
  'a.products': ['المنتجات', 'Products'], 'a.categories': ['التصنيفات', 'Categories'], 'a.applications': ['طلبات الانضمام', 'Applications'],
  'a.media': ['الصور والوسائط', 'Media'], 'a.settings': ['إعدادات الموقع', 'Site settings'], 'a.users': ['المسؤولون', 'Admins'],
  'a.account': ['حسابي', 'My account'], 'a.add': ['إضافة', 'Add'], 'a.edit': ['تعديل', 'Edit'], 'a.delete': ['حذف', 'Delete'],
  'a.save': ['حفظ', 'Save'], 'a.saving': ['جارٍ الحفظ…', 'Saving…'], 'a.cancel': ['إلغاء', 'Cancel'], 'a.close': ['إغلاق', 'Close'],
  'a.saved': ['تم الحفظ', 'Saved'], 'a.deleted': ['تم الحذف', 'Deleted'], 'a.confirmDelete': ['هل أنت متأكد من الحذف؟ لا يمكن التراجع.', 'Delete this item? This cannot be undone.'],
  'a.search': ['بحث…', 'Search…'], 'a.empty': ['لا توجد عناصر.', 'Nothing here yet.'], 'a.actions': ['إجراءات', 'Actions'],
  'a.image': ['الصورة', 'Image'], 'a.choose': ['اختيار صورة', 'Choose image'], 'a.clear': ['إزالة', 'Remove'], 'a.noImage': ['بدون صورة', 'No image'],
  'a.upload': ['رفع صورة', 'Upload image'], 'a.uploading': ['جارٍ الرفع…', 'Uploading…'], 'a.library': ['مكتبة الصور', 'Image library'],
  'a.bundled': ['صور الموقع الجاهزة', 'Built-in artwork'], 'a.uploaded': ['صورك المرفوعة', 'Your uploads'], 'a.mediaHint': ['PNG أو JPG أو WEBP أو GIF حتى 5 ميغابايت.', 'PNG, JPG, WEBP or GIF up to 5 MB.'],
  'a.title': ['العنوان', 'Title'], 'a.summary': ['ملخص قصير', 'Short summary'], 'a.body': ['المحتوى', 'Content'], 'a.pinned': ['تثبيت في الأعلى', 'Pin to top'],
  'a.published': ['منشور', 'Published'], 'a.draft': ['مسودة', 'Draft'], 'a.date': ['التاريخ', 'Date'], 'a.status': ['الحالة', 'Status'],
  'a.name': ['الاسم', 'Name'], 'a.role': ['الدور', 'Role'], 'a.bio': ['نبذة', 'Bio'], 'a.social': ['رابط اجتماعي', 'Social link'],
  'a.order': ['الترتيب', 'Order'], 'a.active': ['ظاهر في الموقع', 'Visible on site'], 'a.slug': ['المعرّف (slug)', 'Slug'],
  'a.slugHint': ['حروف إنجليزية صغيرة وأرقام وشرطات. اتركه فارغًا ليُنشأ تلقائيًا.', 'Lowercase letters, numbers and dashes. Leave empty to auto-generate.'],
  'a.icon': ['الأيقونة', 'Icon'], 'a.category': ['التصنيف', 'Category'], 'a.price': ['السعر (عملة SCRAP)', 'Price (SCRAP Coins)'],
  'a.rarity': ['الندرة', 'Rarity'], 'a.desc': ['الوصف', 'Description'], 'a.featured': ['مميّز في الصفحة الرئيسية', 'Featured on home page'],
  'a.stats': ['الإحصائيات (0-100)', 'Stats (0-100)'], 'a.nameAr': ['الاسم', 'Name'],
  'a.gamertag': ['اسم اللاعب', 'Gamertag'], 'a.discord': ['ديسكورد', 'Discord'], 'a.message': ['الرسالة', 'Message'],
  'st.new': ['جديد', 'New'], 'st.accepted': ['مقبول', 'Accepted'], 'st.rejected': ['مرفوض', 'Rejected'],
  'a.total': ['الإجمالي', 'Total'], 'a.newApps': ['طلبات جديدة', 'New applications'], 'a.latestApps': ['آخر طلبات الانضمام', 'Latest applications'],
  'a.hello': ['مرحبًا', 'Hello'], 'a.fileName': ['الملف', 'File'], 'a.size': ['الحجم', 'Size'], 'a.forceDelete': ['هذه الصورة مستخدمة في المحتوى. حذفها سيترك صورًا مكسورة. هل تريد المتابعة؟', 'This image is in use. Deleting it will leave broken images. Continue?'],
  'a.currentPw': ['كلمة المرور الحالية', 'Current password'], 'a.newPw': ['كلمة المرور الجديدة', 'New password'], 'a.pwHint': ['10 أحرف على الأقل، وتحتوي على حروف وأرقام.', 'At least 10 characters, with letters and numbers.'],
  'a.changePw': ['تغيير كلمة المرور', 'Change password'], 'a.pwChanged': ['تم تغيير كلمة المرور', 'Password changed'],
  'a.mustChange': ['لأمان حسابك، يجب تغيير كلمة المرور قبل المتابعة.', 'For your account security, change your password before continuing.'],
  'a.newAdmin': ['مسؤول جديد', 'New admin'], 'a.resetPw': ['تعيين كلمة مرور', 'Set password'], 'a.lastLogin': ['آخر دخول', 'Last login'], 'a.owner': ['المالك', 'Owner'], 'a.admin': ['مسؤول', 'Admin'],
  'a.usersHint': ['المسؤول الجديد سيُطلب منه تغيير كلمة المرور عند أول دخول.', 'A new admin must change their password on first sign-in.'],
  'a.contentTexts': ['نصوص بلغتين: العربية والإنجليزية', 'Bilingual texts: Arabic and English'],
  'g.hero': ['القسم الرئيسي (Hero)', 'Hero section'], 'g.about': ['من نحن والأرقام', 'About & numbers'], 'g.intro': ['مقدمات الأقسام', 'Section intros'],
  'g.look': ['الخلفيات والمظهر', 'Backgrounds & look'], 'g.social': ['الروابط الاجتماعية', 'Social links'], 'g.seo': ['SEO والتذييل', 'SEO & footer'],
  's.hero_kicker': ['السطر الصغير', 'Kicker line'], 's.hero_title': ['العنوان الرئيسي', 'Main headline'], 's.hero_subtitle': ['النص التعريفي', 'Intro text'],
  's.hero_image': ['صورة الخلفية الرئيسية', 'Hero background image'], 's.about_title': ['عنوان "من نحن"', '"About" title'], 's.about_text': ['نبذة عن العصابة', 'About text'], 's.about_text2': ['نبذة (فقرة ثانية)', 'About text (2nd paragraph)'],
  's.value1_title': ['قيمة 1: العنوان', 'Value 1: title'], 's.value1_text': ['قيمة 1: النص', 'Value 1: text'], 's.value2_title': ['قيمة 2: العنوان', 'Value 2: title'], 's.value2_text': ['قيمة 2: النص', 'Value 2: text'],
  's.value3_title': ['قيمة 3: العنوان', 'Value 3: title'], 's.value3_text': ['قيمة 3: النص', 'Value 3: text'],
  's.stat1_value': ['رقم 1', 'Number 1'], 's.stat1_label': ['وصف الرقم 1', 'Label 1'], 's.stat2_value': ['رقم 2', 'Number 2'], 's.stat2_label': ['وصف الرقم 2', 'Label 2'], 's.stat3_value': ['رقم 3', 'Number 3'], 's.stat3_label': ['وصف الرقم 3', 'Label 3'],
  's.gang_intro': ['مقدمة صفحة العصابة', 'Crew page intro'], 's.news_intro': ['مقدمة الأخبار', 'News intro'], 's.shop_intro': ['مقدمة المتجر', 'Shop intro'], 's.join_title': ['عنوان الانضمام', 'Join title'], 's.join_text': ['نص الانضمام', 'Join text'],
  's.logo_image': ['الشعار (اختياري)', 'Logo (optional)'], 's.page_bg_image': ['خلفية الصفحات (اختياري)', 'Page background (optional)'], 's.og_image': ['صورة المشاركة على السوشيال', 'Social share image'],
  's.accent_color': ['اللون الأحمر الرئيسي', 'Main accent colour'], 's.smoke_intensity': ['كثافة الدخان', 'Smoke intensity'], 's.glow_intensity': ['شدة الإضاءة', 'Glow intensity'],
  's.url_discord': ['رابط ديسكورد', 'Discord link'], 's.url_youtube': ['رابط يوتيوب', 'YouTube link'], 's.url_x': ['رابط X', 'X link'], 's.url_twitch': ['رابط تويتش', 'Twitch link'],
  's.site_tagline': ['وصف الموقع المختصر', 'Site tagline'], 's.seo_description': ['وصف محركات البحث (SEO)', 'SEO description'], 's.footer_text': ['نص التذييل', 'Footer text'],
};
addStrings({ ar: Object.fromEntries(Object.entries(A).map(([k, v]) => [k, v[0]])), en: Object.fromEntries(Object.entries(A).map(([k, v]) => [k, v[1]])) });
const RAR = ['common', 'uncommon', 'rare', 'epic', 'legendary'];
const ICONS = ['gun', 'blade', 'shield', 'chip', 'wheel', 'mask', 'skull', 'bolt'];
const RAR_T = { ar: { common: 'عادي', uncommon: 'غير شائع', rare: 'نادر', epic: 'ملحمي', legendary: 'أسطوري' }, en: { common: 'Common', uncommon: 'Uncommon', rare: 'Rare', epic: 'Epic', legendary: 'Legendary' } };

/* -------------------------------------------------------------------- state */
const app = $('#app');
let csrf = '', me = null;

async function api(method, url, body, raw) {
  const headers = {};
  if (method !== 'GET') headers['X-CSRF-Token'] = csrf;
  if (body !== undefined && !raw) headers['Content-Type'] = 'application/json';
  let res;
  try { res = await fetch(url, { method, headers, body: raw ? body : body !== undefined ? JSON.stringify(body) : undefined, credentials: 'same-origin' }); }
  catch (e) { throw Object.assign(new Error('net'), { code: 'network_error', data: {} }); }
  let data = null; try { data = await res.json(); } catch (e) { /* empty */ }
  if (!res.ok) {
    const err = Object.assign(new Error((data && data.error) || 'error'), { status: res.status, code: data && data.error, data: data || {} });
    if (res.status === 401 && me) { me = null; showLogin(errorText(err)); }
    throw err;
  }
  return data;
}
const toast = (msg, kind = 'ok') => {
  const el = h('div', { class: 'toast ' + kind }, msg); $('#toasts').append(el); setTimeout(() => el.remove(), 3800);
};
const fail = (e) => toast(errorText(e) + (e.data && e.data.field ? ` (${e.data.field})` : ''), 'err');

/* -------------------------------------------------------------------- login */
function showLogin(note) {
  me = null; csrf = '';
  const err = h('p', { class: 'msg-err', role: 'alert', hidden: !note }, note || '');
  const btn = h('button', { class: 'btn btn-primary', type: 'submit' }, t('a.signin'));
  const form = h('form', { class: 'login', novalidate: true },
    h('div', { class: 'logo' }, h('img', { src: '/assets/art/logo.svg', alt: '' }), h('b', null, 'SCRAP')),
    h('h1', null, t('a.login')),
    h('div', { class: 'field' }, h('label', { for: 'u' }, t('a.username')), h('input', { class: 'input', id: 'u', name: 'username', autocomplete: 'username', required: true, autofocus: true, dir: 'ltr' })),
    h('div', { class: 'field' }, h('label', { for: 'p' }, t('a.password')), h('input', { class: 'input', id: 'p', name: 'password', type: 'password', autocomplete: 'current-password', required: true, dir: 'ltr' })),
    err, btn, langMini());
  form.addEventListener('submit', async (e) => {
    e.preventDefault(); err.hidden = true; btn.disabled = true;
    try {
      const d = await api('POST', '/api/admin/login', { username: form.username.value, password: form.password.value });
      csrf = d.csrf; me = d; start();
    } catch (ex) { err.textContent = errorText(ex); err.hidden = false; form.password.select(); } finally { btn.disabled = false; }
  });
  app.replaceChildren(h('div', { class: 'login-wrap' }, form));
}
const langMini = () => h('div', { class: 'lang-mini', style: { justifySelf: 'center' } },
  ['ar', 'en'].map((l) => h('button', { type: 'button', class: getLang() === l ? 'on' : '', onclick: () => setLang(l) }, l.toUpperCase())));

/* -------------------------------------------------------------------- shell */
const NAV = [['dashboard', 'layout'], ['news'], ['members'], ['products'], ['categories'], ['applications'], ['media'], ['settings'], ['users', 'owner'], ['account']];
let counts = {};

function shell(page, body) {
  const links = NAV.filter(([, r]) => r !== 'owner' || me.role === 'owner').map(([k]) =>
    h('a', { href: '#/' + k, class: page === k ? 'is-active' : '', onclick: () => $('.shell') && $('.shell').classList.remove('nav-open') },
      h('span', null, t('a.' + k)), k === 'applications' && counts.applications_new ? h('span', { class: 'badge' }, counts.applications_new) : null));
  const sh = h('div', { class: 'shell' },
    h('aside', { class: 'side' }, h('div', { class: 'logo' }, h('img', { src: '/assets/art/logo.svg', alt: '' }), h('b', null, 'SCRAP')), links, h('div', { class: 'spacer' }),
      h('a', { href: '/', target: '_blank', rel: 'noopener' }, t('a.viewsite')),
      h('a', { href: '#', onclick: async (e) => { e.preventDefault(); try { await api('POST', '/api/admin/logout'); } catch (x) { /* ignore */ } showLogin(); } }, t('a.signout'))),
    h('main', { class: 'main' },
      h('div', { class: 'topbar' },
        h('button', { class: 'btn nav-toggle', type: 'button', 'aria-label': 'menu', onclick: () => sh.classList.toggle('nav-open') }, icon('menu')),
        h('h1', null, t('a.' + page)), h('span', { class: 'who' }, me.username), langMini()),
      body));
  app.replaceChildren(sh);
}

/* -------------------------------------------------------------------- modal */
function modal(title, body, footer, { wide = false } = {}) {
  const prev = document.activeElement;
  const close = () => { ov.remove(); document.removeEventListener('keydown', onKey); prev && prev.focus && prev.focus(); };
  const onKey = (e) => { if (e.key === 'Escape') close(); };
  const ov = h('div', { class: 'overlay', onmousedown: (e) => { if (e.target === ov) close(); } },
    h('div', { class: 'modal' + (wide ? ' wide' : ''), role: 'dialog', 'aria-modal': 'true', 'aria-label': title },
      h('header', null, h('h2', null, title), h('button', { class: 'x', type: 'button', 'aria-label': t('a.close'), onclick: close }, '×')),
      h('div', { class: 'body' }, body), footer ? h('footer', null, footer(close)) : null));
  document.body.append(ov); document.addEventListener('keydown', onKey);
  const first = ov.querySelector('input,textarea,select'); first && first.focus();
  return { close, el: ov };
}
const confirmBox = (msg) => new Promise((res) => {
  const m = modal(t('a.delete'), h('p', null, msg), (close) => [
    h('button', { class: 'btn', type: 'button', onclick: () => { close(); res(false); } }, t('a.cancel')),
    h('button', { class: 'btn btn-danger', type: 'button', onclick: () => { close(); res(true); } }, t('a.delete'))]);
  m.el.addEventListener('mousedown', (e) => { if (e.target === m.el) res(false); });
});

/* ------------------------------------------------------------- image picker */
function mediaPicker(onPick) {
  const grid = h('div'), err = h('p', { class: 'msg-err', hidden: true });
  const fileIn = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp,image/gif', hidden: true });
  const upBtn = h('button', { class: 'btn btn-primary', type: 'button', onclick: () => fileIn.click() }, icon('arrow'), t('a.upload'));
  const m = modal(t('a.library'), h('div', { style: { display: 'grid', gap: '1rem' } }, h('div', { class: 'toolbar' }, upBtn, fileIn, h('span', { class: 'hint' }, t('a.mediaHint'))), err, grid), null, { wide: true });
  const item = (x) => h('button', { type: 'button', class: 'media-item', onclick: () => { onPick(x.url); m.close(); } }, h('img', { src: x.url, alt: '', loading: 'lazy' }), h('span', null, x.original || x.filename));
  async function load() {
    const d = await api('GET', '/api/admin/media');
    grid.replaceChildren(
      h('h3', { class: 'section-h' }, t('a.uploaded')),
      d.items.length ? h('div', { class: 'media-grid' }, d.items.map(item)) : h('p', { class: 'hint' }, t('a.empty')),
      h('h3', { class: 'section-h' }, t('a.bundled')), h('div', { class: 'media-grid' }, d.bundled.map(item)));
  }
  fileIn.addEventListener('change', async () => {
    const f = fileIn.files[0]; if (!f) return;
    err.hidden = true; upBtn.disabled = true; upBtn.lastChild.textContent = t('a.uploading');
    try { const r = await api('POST', '/api/admin/media?name=' + encodeURIComponent(f.name), f, true); onPick(r.url); m.close(); }
    catch (e) { err.textContent = errorText(e); err.hidden = false; } finally { upBtn.disabled = false; upBtn.lastChild.textContent = t('a.upload'); }
  });
  load().catch((e) => { err.textContent = errorText(e); err.hidden = false; });
}

/* ------------------------------------------------------------- form builder */
/* field: {k, type, label, required, opts, hint, max, lo, hi}; type 'pair' = k_ar + k_en */
const F = {
  text: (k, label, o = {}) => ({ k, type: 'text', label, ...o }), long: (k, label, o = {}) => ({ k, type: 'long', label, ...o }),
  pair: (k, label, o = {}) => ({ k, type: 'pair', label, ...o }), image: (k, label = 'a.image') => ({ k, type: 'image', label }),
  int: (k, label, o = {}) => ({ k, type: 'int', label, ...o }), bool: (k, label) => ({ k, type: 'bool', label }),
  select: (k, label, opts, o = {}) => ({ k, type: 'select', label, opts, ...o }),
};

function inputFor(f, value) {
  const common = { class: 'input', name: f.k };
  switch (f.type) {
    case 'text': return { el: h('input', { ...common, type: 'text', maxlength: f.max || 200, required: f.required, dir: f.dir, value: value ?? '' }), get: (e) => e.value };
    case 'long': { const el = h('textarea', { ...common, rows: f.rows || 4, maxlength: f.max || 5000 }); el.value = value ?? ''; return { el, get: (e) => e.value }; }
    case 'int': return { el: h('input', { ...common, type: 'number', min: f.lo ?? 0, max: f.hi ?? 100000000, step: 1, value: value ?? f.def ?? 0 }), get: (e) => e.value };
    case 'bool': { const el = h('input', { type: 'checkbox', name: f.k, checked: !!value }); return { el, wrap: h('label', { class: 'check' }, el, h('span', null, t(f.label))), get: (e) => e.checked }; }
    case 'select': { const el = h('select', common, f.opts().map(([v, l]) => h('option', { value: v }, l))); el.value = String(value ?? f.def ?? ''); return { el, get: (e) => e.value }; }
    default: throw new Error(f.type);
  }
}

function imageField(f, value) {
  let cur = value || '';
  const prev = h('div', { class: 'prev' });
  const draw = () => { prev.replaceChildren(safeImg(cur) ? h('img', { src: cur, alt: '' }) : h('span', null, t('a.noImage'))); clr.hidden = !cur; };
  const clr = h('button', { class: 'btn btn-sm', type: 'button', onclick: () => { cur = ''; draw(); } }, t('a.clear'));
  const wrap = h('div', { class: 'imgpick' }, prev, h('div', { style: { display: 'flex', gap: '.5rem', flexWrap: 'wrap' } },
    h('button', { class: 'btn btn-sm', type: 'button', onclick: () => mediaPicker((u) => { cur = u; draw(); }) }, t('a.choose')), clr));
  draw();
  return { wrap, get: () => cur };
}

function buildForm(fields, data) {
  const getters = {}, nodes = [];
  const wrapField = (label, node, hint) => h('div', { class: 'field' }, h('label', null, label), node, hint ? h('small', { class: 'hint' }, hint) : null);
  let grid = null;
  const flush = () => { grid = null; };
  for (const f of fields) {
    if (f.type === 'section') { flush(); nodes.push(h('h3', { class: 'section-h' }, t(f.label))); continue; }
    if (f.type === 'ro') { flush(); nodes.push(h('div', { class: 'field' }, h('label', null, t(f.label)), h('p', { style: { whiteSpace: 'pre-wrap', background: 'rgba(255,255,255,.04)', padding: '.6rem .8rem', borderRadius: '6px', margin: 0 } }, data[f.k] || '—'))); continue; }
    if (f.type === 'pair') {
      flush();
      const ia = inputFor({ ...f.sub, k: f.k + '_ar', dir: 'rtl' }, data[f.k + '_ar']), ie = inputFor({ ...f.sub, k: f.k + '_en', dir: 'ltr' }, data[f.k + '_en']);
      ia.el.setAttribute('dir', 'rtl'); ie.el.setAttribute('dir', 'ltr'); ia.el.lang = 'ar'; ie.el.lang = 'en';
      getters[f.k + '_ar'] = () => ia.get(ia.el); getters[f.k + '_en'] = () => ie.get(ie.el);
      nodes.push(h('div', { class: 'pair' },
        h('div', { class: 'field' }, h('label', null, t(f.label), h('span', { class: 'tagl' }, 'AR')), ia.el),
        h('div', { class: 'field' }, h('label', null, t(f.label), h('span', { class: 'tagl' }, 'EN')), ie.el)));
      continue;
    }
    if (f.type === 'image') { flush(); const im = imageField(f, data[f.k]); getters[f.k] = im.get; nodes.push(h('div', { class: 'field' }, h('label', null, t(f.label)), im.wrap)); continue; }
    const inp = inputFor(f, data[f.k]);
    getters[f.k] = () => inp.get(inp.el);
    const node = inp.wrap || wrapField(t(f.label), inp.el, f.hint && t(f.hint));
    if (['int', 'select', 'bool', 'text'].includes(f.type) && !f.full) { if (!grid) { grid = h('div', { class: 'grid2' }); nodes.push(grid); } grid.append(node); }
    else { flush(); nodes.push(node); }
  }
  return { nodes, collect: () => Object.fromEntries(Object.entries(getters).map(([k, g]) => [k, g()])) };
}

/* -------------------------------------------------------- generic CRUD page */
async function crudPage(cfg) {
  const box = h('div'), list = h('div');
  let items = [], q = '';
  const search = h('input', { class: 'input grow', type: 'search', placeholder: t('a.search'), 'aria-label': t('a.search'), oninput: (e) => { q = e.target.value.toLowerCase(); draw(); } });
  const addBtn = cfg.noCreate ? null : h('button', { class: 'btn btn-primary', type: 'button', onclick: () => openEdit(null) }, '+ ', t('a.add'));
  box.append(h('div', { class: 'toolbar' }, search, addBtn), list);

  async function load() { items = (await api('GET', `/api/admin/${cfg.name}`)).items; if (cfg.after) await cfg.after(); draw(); }
  function draw() {
    const rows = items.filter((r) => !q || JSON.stringify(Object.values(r)).toLowerCase().includes(q));
    if (!rows.length) { list.replaceChildren(h('div', { class: 'table-wrap' }, h('p', { class: 'empty' }, t('a.empty')))); return; }
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null,
      h('thead', null, h('tr', null, cfg.columns.map((c) => h('th', null, t(c.label))), h('th', { class: 'actions' }, t('a.actions')))),
      h('tbody', null, rows.map((r) => h('tr', null, cfg.columns.map((c) => h('td', { class: c.cls }, c.render(r))),
        h('td', { class: 'actions' }, h('button', { class: 'btn btn-sm', type: 'button', onclick: () => openEdit(r) }, t('a.edit')),
          h('button', { class: 'btn btn-sm btn-danger', type: 'button', onclick: () => del(r) }, t('a.delete')))))))));
  }
  async function del(r) {
    if (!(await confirmBox(t('a.confirmDelete')))) return;
    try { await api('DELETE', `/api/admin/${cfg.name}/${r.id}`); toast(t('a.deleted')); await load(); refreshCounts(); } catch (e) { fail(e); }
  }
  function openEdit(row) {
    const form = buildForm(cfg.fields(), row || cfg.defaults || {});
    const err = h('p', { class: 'msg-err', hidden: true, role: 'alert' });
    const body = h('form', { style: { display: 'grid', gap: '1rem' }, novalidate: true }, form.nodes, err);
    const save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
    const m = modal(t(row ? 'a.edit' : 'a.add'), body, (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save], { wide: true });
    const submit = async () => {
      err.hidden = true; save.disabled = true; save.textContent = t('a.saving');
      try {
        const payload = form.collect();
        await (row ? api('PUT', `/api/admin/${cfg.name}/${row.id}`, payload) : api('POST', `/api/admin/${cfg.name}`, payload));
        m.close(); toast(t('a.saved')); await load(); refreshCounts();
      } catch (e) { err.textContent = errorText(e) + (e.data && e.data.field ? ` — ${e.data.field}` : ''); err.hidden = false; body.scrollIntoView({ block: 'start' }); }
      finally { save.disabled = false; save.textContent = t('a.save'); }
    };
    save.addEventListener('click', submit);
    body.addEventListener('submit', (e) => { e.preventDefault(); submit(); });
  }
  await load();
  return box;
}

const thumb = (r) => (safeImg(r.image) ? h('img', { class: 'thumb', src: r.image, alt: '', loading: 'lazy' }) : h('span', { class: 'hint' }, '—'));
const nm = (r, f) => L(r, f);
let catCache = [];

const PAGES = {
  news: () => crudPage({
    name: 'news', defaults: { published: 1 },
    columns: [{ label: 'a.image', render: thumb }, { label: 'a.title', cls: 'title-cell', render: (r) => [nm(r, 'title'), h('span', { class: 'sub' }, getLang() === 'ar' ? r.title_en : r.title_ar)] },
      { label: 'a.date', render: (r) => fmtDate(r.created_at) },
      { label: 'a.status', render: (r) => [h('span', { class: 'pill ' + (r.published ? 'ok' : 'warn') }, t(r.published ? 'a.published' : 'a.draft')), r.pinned ? h('span', { class: 'pill hot' }, t('a.pinned')) : null] }],
    fields: () => [F.pair('title', 'a.title', { sub: { type: 'text', required: true, max: 200 } }), F.pair('summary', 'a.summary', { sub: { type: 'long', rows: 2, max: 400 } }),
      F.pair('body', 'a.body', { sub: { type: 'long', rows: 10, max: 20000 } }), F.image('image'), F.bool('pinned', 'a.pinned'), F.bool('published', 'a.published')],
  }),
  members: () => crudPage({
    name: 'members', defaults: { active: 1, sort_order: 0 },
    columns: [{ label: 'a.image', render: thumb }, { label: 'a.name', cls: 'title-cell', render: (r) => r.name }, { label: 'a.role', render: (r) => nm(r, 'role') },
      { label: 'a.order', render: (r) => r.sort_order }, { label: 'a.status', render: (r) => h('span', { class: 'pill ' + (r.active ? 'ok' : 'warn') }, t(r.active ? 'a.published' : 'a.draft')) }],
    fields: () => [F.text('name', 'a.name', { required: true, max: 60, dir: 'ltr' }), F.pair('role', 'a.role', { sub: { type: 'text', max: 80 } }), F.pair('bio', 'a.bio', { sub: { type: 'long', rows: 3, max: 600 } }),
      F.image('image'), F.text('social_url', 'a.social', { max: 300, dir: 'ltr', full: true }), F.int('sort_order', 'a.order', { hi: 9999 }), F.bool('active', 'a.active')],
  }),
  categories: () => crudPage({
    name: 'categories', defaults: { icon: 'blade', sort_order: 0 },
    columns: [{ label: 'a.name', cls: 'title-cell', render: (r) => [nm(r, 'name'), h('span', { class: 'sub' }, r.slug)] }, { label: 'a.icon', render: (r) => icon(r.icon) }, { label: 'a.order', render: (r) => r.sort_order }],
    fields: () => [F.pair('name', 'a.name', { sub: { type: 'text', required: true, max: 60 } }), F.text('slug', 'a.slug', { max: 40, dir: 'ltr', hint: 'a.slugHint' }),
      F.select('icon', 'a.icon', () => ICONS.map((i) => [i, i])), F.int('sort_order', 'a.order', { hi: 9999 })],
  }),
  products: async () => {
    catCache = (await api('GET', '/api/admin/categories')).items;
    if (!catCache.length) return h('p', { class: 'empty' }, t('a.categories') + ': ' + t('a.empty'));
    const catName = (id) => { const c = catCache.find((x) => x.id === id); return c ? nm(c, 'name') : '?'; };
    return crudPage({
      name: 'products', defaults: { rarity: 'common', price: 100, active: 1, category_id: catCache[0].id, stat_power: 50, stat_speed: 50, stat_range: 50, stat_control: 50 },
      columns: [{ label: 'a.image', render: thumb }, { label: 'a.name', cls: 'title-cell', render: (r) => [nm(r, 'name'), h('span', { class: 'sub' }, r.slug)] },
        { label: 'a.category', render: (r) => catName(r.category_id) }, { label: 'a.price', render: (r) => fmtNum(r.price) },
        { label: 'a.rarity', render: (r) => h('span', { class: 'pill' }, RAR_T[getLang()][r.rarity]) },
        { label: 'a.status', render: (r) => [h('span', { class: 'pill ' + (r.active ? 'ok' : 'warn') }, t(r.active ? 'a.published' : 'a.draft')), r.featured ? h('span', { class: 'pill hot' }, '★') : null] }],
      fields: () => [F.pair('name', 'a.name', { sub: { type: 'text', required: true, max: 100 } }), F.pair('desc', 'a.desc', { sub: { type: 'long', rows: 3, max: 1500 } }),
        F.select('category_id', 'a.category', () => catCache.map((c) => [c.id, nm(c, 'name')])), F.int('price', 'a.price', { hi: 100000000 }),
        F.select('rarity', 'a.rarity', () => RAR.map((r) => [r, RAR_T[getLang()][r]])), F.text('slug', 'a.slug', { max: 60, dir: 'ltr', hint: 'a.slugHint' }),
        F.image('image'), { type: 'section', label: 'a.stats' },
        F.int('stat_power', 'stat.power', { hi: 100 }), F.int('stat_speed', 'stat.speed', { hi: 100 }), F.int('stat_range', 'stat.range', { hi: 100 }), F.int('stat_control', 'stat.control', { hi: 100 }),
        F.bool('featured', 'a.featured'), F.bool('active', 'a.active')],
    });
  },
  applications: () => crudPage({
    name: 'applications', noCreate: true,
    columns: [{ label: 'a.gamertag', cls: 'title-cell', render: (r) => r.gamertag }, { label: 'a.discord', render: (r) => r.discord || '—' },
      { label: 'a.message', render: (r) => (r.message || '—').slice(0, 70) }, { label: 'a.date', render: (r) => fmtDate(r.created_at) },
      { label: 'a.status', render: (r) => h('span', { class: 'pill ' + ({ new: 'warn', accepted: 'ok', rejected: 'bad' }[r.status]) }, t('st.' + r.status)) }],
    fields: () => [{ type: 'ro', k: 'gamertag', label: 'a.gamertag' }, { type: 'ro', k: 'discord', label: 'a.discord' }, { type: 'ro', k: 'message', label: 'a.message' },
      F.select('status', 'a.status', () => ['new', 'accepted', 'rejected'].map((x) => [x, t('st.' + x)]))],
  }),
};

/* ---------------------------------------------------------- bespoke pages */
async function dashboard() {
  const s = await api('GET', '/api/admin/stats'); counts = s;
  const card = (n, label, href) => h('a', { class: 'stat', href }, h('b', null, fmtNum(n)), h('span', null, label));
  return h('div', null,
    h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, `${t('a.hello')}, ${me.username}`),
    h('div', { class: 'cards' }, card(s.applications_new, t('a.newApps'), '#/applications'), card(s.news, t('a.news'), '#/news'), card(s.products, t('a.products'), '#/products'),
      card(s.members, t('a.members'), '#/members'), card(s.categories, t('a.categories'), '#/categories'), card(s.media, t('a.media'), '#/media')),
    h('div', { class: 'panel' }, h('h2', null, t('a.latestApps')),
      s.latest_applications.length ? h('div', { class: 'table-wrap' }, h('table', null, h('tbody', null, s.latest_applications.map((r) => h('tr', null, h('td', { class: 'title-cell' }, r.gamertag), h('td', null, r.discord || '—'), h('td', null, fmtDate(r.created_at)),
        h('td', null, h('span', { class: 'pill ' + ({ new: 'warn', accepted: 'ok', rejected: 'bad' }[r.status]) }, t('st.' + r.status)))))))) : h('p', { class: 'hint' }, t('a.empty'))));
}

async function mediaPage() {
  const root = h('div'), grid = h('div'), err = h('p', { class: 'msg-err', hidden: true });
  const fileIn = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp,image/gif', multiple: true, hidden: true });
  const upBtn = h('button', { class: 'btn btn-primary', type: 'button', onclick: () => fileIn.click() }, '+ ', t('a.upload'));
  root.append(h('div', { class: 'toolbar' }, upBtn, fileIn, h('span', { class: 'hint' }, t('a.mediaHint'))), err, grid);
  async function load() {
    const d = await api('GET', '/api/admin/media');
    const del = async (x) => {
      if (!(await confirmBox(t('a.confirmDelete')))) return;
      try { await api('DELETE', `/api/admin/media/${x.id}`); } catch (e) {
        if (e.code === 'media_in_use') { if (!(await confirmBox(t('a.forceDelete')))) return; try { await api('DELETE', `/api/admin/media/${x.id}?force=1`); } catch (e2) { return fail(e2); } } else return fail(e);
      }
      toast(t('a.deleted')); load();
    };
    grid.replaceChildren(h('h3', { class: 'section-h' }, t('a.uploaded')),
      d.items.length ? h('div', { class: 'media-grid' }, d.items.map((x) => h('div', { class: 'media-item', style: { cursor: 'default' } }, h('img', { src: x.url, alt: '', loading: 'lazy' }), h('span', null, `${x.original || x.filename} · ${(x.size / 1024).toFixed(0)} KB`),
        h('button', { class: 'del', type: 'button', onclick: () => del(x), 'aria-label': t('a.delete') }, '×')))) : h('p', { class: 'hint' }, t('a.empty')),
      h('h3', { class: 'section-h' }, t('a.bundled')), h('div', { class: 'media-grid' }, d.bundled.map((x) => h('div', { class: 'media-item', style: { cursor: 'default' } }, h('img', { src: x.url, alt: '', loading: 'lazy' }), h('span', null, x.filename)))));
  }
  fileIn.addEventListener('change', async () => {
    err.hidden = true; upBtn.disabled = true;
    for (const f of fileIn.files) { try { await api('POST', '/api/admin/media?name=' + encodeURIComponent(f.name), f, true); } catch (e) { err.textContent = `${f.name}: ${errorText(e)}`; err.hidden = false; } }
    fileIn.value = ''; upBtn.disabled = false; toast(t('a.saved')); load();
  });
  await load(); return root;
}

/* settings */
const SET_GROUPS = [
  ['g.hero', [['hero_kicker', 'text'], ['hero_title', 'text'], ['hero_subtitle', 'long'], ['hero_image', 'image']]],
  ['g.about', [['about_title', 'text'], ['about_text', 'long'], ['about_text2', 'long'], ['value1_title', 'text'], ['value1_text', 'long'], ['value2_title', 'text'], ['value2_text', 'long'], ['value3_title', 'text'], ['value3_text', 'long'],
    ['stat1_value', 'plain'], ['stat1_label', 'text'], ['stat2_value', 'plain'], ['stat2_label', 'text'], ['stat3_value', 'plain'], ['stat3_label', 'text']]],
  ['g.intro', [['gang_intro', 'long'], ['news_intro', 'long'], ['shop_intro', 'long'], ['join_title', 'text'], ['join_text', 'long']]],
  ['g.look', [['logo_image', 'image'], ['page_bg_image', 'image'], ['og_image', 'image'], ['accent_color', 'color'], ['smoke_intensity', 'range'], ['glow_intensity', 'range']]],
  ['g.social', [['url_discord', 'url'], ['url_youtube', 'url'], ['url_x', 'url'], ['url_twitch', 'url']]],
  ['g.seo', [['site_tagline', 'text'], ['seo_description', 'long'], ['footer_text', 'long']]],
];

async function settingsPage() {
  const cur = (await api('GET', '/api/admin/settings')).settings;
  const getters = {}, root = h('div');
  const plainVal = (k) => (cur[k] && (cur[k].en || cur[k].ar)) || '';
  for (const [gk, items] of SET_GROUPS) {
    const sec = h('div', { class: 'panel setting-block' }, h('h2', null, t(gk)));
    const grid = h('div', { style: { display: 'grid', gap: '1rem' } });
    for (const [k, kind] of items) {
      const label = t('s.' + k);
      if (kind === 'text' || kind === 'long') {
        const mk = (l) => { const el = kind === 'long' ? h('textarea', { class: 'input', rows: 3, maxlength: 2000 }) : h('input', { class: 'input', maxlength: 200 }); el.value = (cur[k] && cur[k][l]) || ''; el.dir = l === 'ar' ? 'rtl' : 'ltr'; el.lang = l; return el; };
        const a = mk('ar'), e = mk('en'); getters[k] = () => ({ ar: a.value, en: e.value });
        grid.append(h('div', { class: 'pair' }, h('div', { class: 'field' }, h('label', null, label, h('span', { class: 'tagl' }, 'AR')), a), h('div', { class: 'field' }, h('label', null, label, h('span', { class: 'tagl' }, 'EN')), e)));
      } else if (kind === 'image') {
        const im = imageField({}, plainVal(k)); getters[k] = im.get; grid.append(h('div', { class: 'field' }, h('label', null, label), im.wrap));
      } else if (kind === 'range') {
        const out = h('output', null, plainVal(k) || '60'), r = h('input', { type: 'range', min: 0, max: 100, value: plainVal(k) || 60, oninput: () => { out.textContent = r.value; } });
        getters[k] = () => r.value; grid.append(h('div', { class: 'field' }, h('label', null, label), h('div', { class: 'range-row' }, r, out)));
      } else if (kind === 'color') {
        const c = h('input', { class: 'input', type: 'color', value: /^#[0-9a-f]{6}$/i.test(plainVal(k)) ? plainVal(k) : '#e10a22', style: { maxWidth: '120px' } });
        getters[k] = () => c.value; grid.append(h('div', { class: 'field' }, h('label', null, label), c));
      } else {
        const i = h('input', { class: 'input', value: plainVal(k), dir: 'ltr', maxlength: kind === 'url' ? 300 : 12, placeholder: kind === 'url' ? 'https://' : '' });
        getters[k] = () => i.value.trim(); grid.append(h('div', { class: 'field', style: { maxWidth: kind === 'url' ? 'none' : '240px' } }, h('label', null, label), i));
      }
    }
    sec.append(grid); root.append(sec);
  }
  const err = h('p', { class: 'msg-err', hidden: true, role: 'alert' });
  const save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
  save.addEventListener('click', async () => {
    err.hidden = true; save.disabled = true; save.textContent = t('a.saving');
    try { await api('PUT', '/api/admin/settings', Object.fromEntries(Object.entries(getters).map(([k, g]) => [k, g()]))); toast(t('a.saved')); }
    catch (e) { err.textContent = errorText(e) + (e.data && e.data.field ? ` — ${e.data.field}` : ''); err.hidden = false; err.scrollIntoView({ block: 'center' }); }
    finally { save.disabled = false; save.textContent = t('a.save'); }
  });
  root.append(err, h('div', { class: 'savebar' }, save)); return root;
}

/* account + users */
function pwForm({ withCurrent, onDone, submitLabel }) {
  const err = h('p', { class: 'msg-err', hidden: true, role: 'alert' }), ok = h('p', { class: 'msg-ok', hidden: true });
  const cur = withCurrent ? h('input', { class: 'input', type: 'password', autocomplete: 'current-password', dir: 'ltr' }) : null;
  const nw = h('input', { class: 'input', type: 'password', autocomplete: 'new-password', dir: 'ltr' });
  const btn = h('button', { class: 'btn btn-primary', type: 'submit' }, submitLabel);
  const form = h('form', { class: 'panel', style: { display: 'grid', gap: '1rem', maxWidth: '460px' }, novalidate: true },
    cur ? h('div', { class: 'field' }, h('label', null, t('a.currentPw')), cur) : null,
    h('div', { class: 'field' }, h('label', null, t('a.newPw')), nw, h('small', { class: 'hint' }, t('a.pwHint'))), err, ok, btn);
  form.addEventListener('submit', async (e) => {
    e.preventDefault(); err.hidden = ok.hidden = true; btn.disabled = true;
    try { await onDone(cur ? cur.value : null, nw.value); if (cur) cur.value = ''; nw.value = ''; } catch (ex) { err.textContent = errorText(ex); err.hidden = false; } finally { btn.disabled = false; }
  });
  return form;
}
async function accountPage() {
  return h('div', null, me.must_change ? h('p', { class: 'msg-err', style: { marginBlockEnd: '1rem' } }, t('a.mustChange')) : null,
    pwForm({ withCurrent: true, submitLabel: t('a.changePw'), onDone: async (c, n) => { await api('POST', '/api/admin/password', { current_password: c, new_password: n }); me.must_change = false; toast(t('a.pwChanged')); route(); } }));
}
async function usersPage() {
  const root = h('div'), list = h('div');
  const add = h('button', { class: 'btn btn-primary', type: 'button', onclick: () => {
    const u = h('input', { class: 'input', dir: 'ltr', autocomplete: 'off' }), p = h('input', { class: 'input', type: 'password', dir: 'ltr', autocomplete: 'new-password' }), err = h('p', { class: 'msg-err', hidden: true });
    const save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
    const m = modal(t('a.newAdmin'), h('div', { style: { display: 'grid', gap: '1rem' } }, h('div', { class: 'field' }, h('label', null, t('a.username')), u), h('div', { class: 'field' }, h('label', null, t('a.password')), p, h('small', { class: 'hint' }, t('a.pwHint') + ' ' + t('a.usersHint'))), err),
      (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save]);
    save.addEventListener('click', async () => { try { await api('POST', '/api/admin/users', { username: u.value, password: p.value }); m.close(); toast(t('a.saved')); load(); } catch (e) { err.textContent = errorText(e); err.hidden = false; } });
  } }, '+ ', t('a.newAdmin'));
  root.append(h('div', { class: 'toolbar' }, add), list);
  async function load() {
    const d = await api('GET', '/api/admin/users');
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, h('th', null, t('a.username')), h('th', null, t('a.role')), h('th', null, t('a.lastLogin')), h('th', { class: 'actions' }, t('a.actions')))),
      h('tbody', null, d.items.map((u) => h('tr', null, h('td', { class: 'title-cell' }, u.username), h('td', null, h('span', { class: 'pill' }, t(u.role === 'owner' ? 'a.owner' : 'a.admin'))), h('td', null, u.last_login ? fmtDate(u.last_login) : '—'),
        h('td', { class: 'actions' }, h('button', { class: 'btn btn-sm', type: 'button', onclick: () => {
          const p = h('input', { class: 'input', type: 'password', dir: 'ltr', autocomplete: 'new-password' }), err = h('p', { class: 'msg-err', hidden: true }), save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
          const m = modal(t('a.resetPw') + ': ' + u.username, h('div', { class: 'field' }, h('label', null, t('a.newPw')), p, h('small', { class: 'hint' }, t('a.pwHint')), err), (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save]);
          save.addEventListener('click', async () => { try { await api('PUT', `/api/admin/users/${u.id}`, { password: p.value }); m.close(); toast(t('a.saved')); } catch (e) { err.textContent = errorText(e); err.hidden = false; } });
        } }, t('a.resetPw')), u.username === me.username ? null : h('button', { class: 'btn btn-sm btn-danger', type: 'button', onclick: async () => { if (await confirmBox(t('a.confirmDelete'))) { try { await api('DELETE', `/api/admin/users/${u.id}`); load(); } catch (e) { fail(e); } } } }, t('a.delete')))))))));
  }
  await load(); return root;
}

/* ------------------------------------------------------------------- router */
async function refreshCounts() { try { counts = await api('GET', '/api/admin/stats'); const b = $('.side .badge'); if (b) b.textContent = counts.applications_new; } catch (e) { /* ignore */ } }

async function route() {
  if (!me) return;
  let page = (location.hash.replace(/^#\/?/, '') || 'dashboard').split('/')[0];
  if (me.must_change) page = 'account';
  if (!NAV.some(([k, r]) => k === page && (r !== 'owner' || me.role === 'owner'))) page = 'dashboard';
  shell(page, h('div', { class: 'loading' }, '…'));
  try {
    const view = await ({ dashboard, account: accountPage, media: mediaPage, settings: settingsPage, users: usersPage }[page] || PAGES[page])();
    if (!me) return;
    if (page !== 'dashboard') await refreshCounts();
    shell(page, view);
  } catch (e) { if (me) shell(page, h('p', { class: 'msg-err' }, errorText(e))); }
}

async function start() {
  if (!me) {
    try { const d = await api('GET', '/api/admin/me'); csrf = d.csrf; me = d; } catch (e) { return showLogin(); }
  }
  route();
}
window.addEventListener('hashchange', route);
onLangChange(() => (me ? route() : showLogin()));
initLang();
start();
