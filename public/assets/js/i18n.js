/* Bilingual engine: AR (default, RTL) / EN (LTR). Language persists in localStorage + a cookie
   (the cookie lets the server render the right language and SEO tags on the first request). */

export const LANGS = ['ar', 'en'];
export const DEFAULT_LANG = 'ar';
const KEY = 'scrap_lang';

const STR = {
  ar: {
    'nav.home': 'الرئيسية', 'nav.news': 'الأخبار', 'nav.gang': 'العصابة', 'nav.shop': 'المتجر', 'nav.sell': 'نشتري منكم', 'nav.join': 'انضم إلينا',
    'nav.menu': 'القائمة', 'nav.close': 'إغلاق', 'nav.main': 'التنقل الرئيسي',
    'lang.label': 'اللغة', 'lang.ar': 'العربية', 'lang.en': 'English',
    'music.title': 'موسيقى الموقع', 'music.play': 'تشغيل', 'music.pause': 'إيقاف', 'music.mute': 'كتم الصوت', 'music.unmute': 'إلغاء الكتم', 'music.volume': 'مستوى الصوت',
    'common.skip': 'تخطَّ إلى المحتوى', 'common.loading': 'جارٍ التحميل…', 'common.retry': 'إعادة المحاولة',
    'common.readMore': 'اقرأ المزيد', 'common.viewAll': 'عرض الكل', 'common.back': 'رجوع', 'common.sc': 'SC',
    'common.currency': 'عملة SCRAP', 'common.newTab': '(يفتح في نافذة جديدة)',
    'err.load': 'تعذّر تحميل المحتوى. تحقّق من الاتصال وحاول مجددًا.',
    'home.cta.join': 'انضم إلى المجتمع', 'home.cta.shop': 'تصفّح المتجر', 'home.scroll': 'مرّر للأسفل',
    'home.crew.title': 'وجوه العصابة', 'home.news.title': 'آخر الأخبار', 'home.shop.title': 'ترسانة مميزة',
    'news.title': 'الأخبار والإعلانات', 'news.pinned': 'مثبّت', 'news.loadMore': 'عرض المزيد',
    'news.empty': 'لا توجد أخبار حاليًا.', 'news.back': 'العودة إلى الأخبار', 'news.more': 'المزيد من الأخبار',
    'gang.title': 'أعضاء العصابة', 'gang.empty': 'لا يوجد أعضاء لعرضهم حاليًا.',
    'shop.title': 'المتجر', 'shop.search': 'ابحث عن عنصر…', 'shop.all': 'الكل', 'shop.categories': 'التصنيفات',
    'shop.sort': 'الترتيب', 'shop.sort.new': 'الأحدث', 'shop.sort.price_asc': 'السعر: الأقل أولًا',
    'shop.sort.price_desc': 'السعر: الأعلى أولًا', 'shop.sort.rarity': 'الأندر أولًا', 'shop.sort.name': 'الاسم',
    'shop.rarityAll': 'كل الندرات', 'shop.count': '{n} عنصر', 'shop.soon': 'سيتم افتتاح المتجر قريباً', 'shop.empty': 'لا توجد عناصر مطابقة لبحثك.',
    'shop.notice': 'جميع العناصر خيالية وللاستخدام داخل اللعبة فقط.',
    'rarity.common': 'عادي', 'rarity.uncommon': 'غير شائع', 'rarity.rare': 'نادر', 'rarity.epic': 'ملحمي',
    'rarity.legendary': 'أسطوري',
    'stat.power': 'القوة', 'stat.speed': 'السرعة', 'stat.range': 'المدى', 'stat.control': 'التحكم',
    'product.price': 'السعر', 'product.stats': 'الإحصائيات', 'product.category': 'التصنيف',
    'product.rarity': 'الندرة', 'product.virtual': 'عنصر افتراضي داخل اللعبة',
    'product.get': 'احصل عليه داخل اللعبة', 'product.related': 'عناصر مشابهة', 'product.back': 'العودة إلى المتجر',
    'join.title': 'انضم إلى SCRAP', 'join.lead': 'قدّم طلبك وسنراجعه خلال أيام قليلة.',
    'join.gamertag': 'اسم اللاعب (Gamertag)', 'join.discord': 'حساب ديسكورد (اختياري)',
    'join.message': 'عرّف بنفسك (اختياري)', 'join.submit': 'إرسال الطلب', 'join.sending': 'جارٍ الإرسال…',
    'join.success': 'وصل طلبك! سنتواصل معك قريبًا.', 'join.or': 'أو', 'join.discordBtn': 'ادخل سيرفر ديسكورد',
    'join.hint.gamertag': 'من حرفين إلى 40 حرفًا',
    'e404.title': 'ضللت الطريق في الخردة؟', 'e404.text': 'الصفحة التي تبحث عنها غير موجودة أو نُقلت.',
    'e404.home': 'العودة إلى الرئيسية',
    'footer.links': 'روابط', 'footer.social': 'تابعنا',
    'err.required_field': 'هذا الحقل مطلوب.', 'err.too_long': 'النص أطول من المسموح.',
    'err.too_many_requests': 'محاولات كثيرة. حاول لاحقًا.', 'err.too_many_attempts': 'محاولات كثيرة. انتظر بضع دقائق ثم حاول مجددًا.',
    'err.network_error': 'تعذّر الاتصال بالخادم.', 'err.server_error': 'حدث خطأ في الخادم. حاول لاحقًا.',
    'err.invalid_field': 'قيمة غير صالحة.', 'err.invalid_credentials': 'اسم المستخدم أو كلمة المرور غير صحيحة.',
    'err.unauthorized': 'انتهت الجلسة. سجّل الدخول من جديد.', 'err.bad_csrf': 'انتهت صلاحية الجلسة. أعد تحميل الصفحة.',
    'err.forbidden': 'لا تملك صلاحية لهذا الإجراء.', 'err.not_found': 'غير موجود.',
    'err.weak_password': 'كلمة المرور ضعيفة: 10 أحرف على الأقل وتحتوي على حروف وأرقام.',
    'err.wrong_password': 'كلمة المرور الحالية غير صحيحة.', 'err.category_in_use': 'لا يمكن حذف تصنيف يحتوي على منتجات.',
    'err.video_too_large': 'الفيديو كبير، الحد الأقصى 40 ميغابايت. ضغّطه أو ارفعه على يوتيوب وحط الرابط.', 'err.unsupported_video': 'نوع الفيديو غير مدعوم (MP4 أو WEBM).',
    'err.media_in_use': 'هذه الصورة مستخدمة في المحتوى.', 'err.unsupported_image': 'نوع الصورة غير مدعوم (PNG أو JPG أو WEBP أو GIF).',
    'err.file_too_large': 'حجم الملف أكبر من 5 ميغابايت.', 'err.empty_file': 'الملف فارغ.',
    'err.invalid_url': 'الرابط غير صالح (يجب أن يبدأ بـ http أو https).', 'err.invalid_image': 'مسار الصورة غير صالح.',
    'err.out_of_range': 'القيمة خارج النطاق المسموح.', 'err.username_taken': 'اسم المستخدم مستخدم بالفعل.',
    'err.cannot_delete_self': 'لا يمكنك حذف حسابك الحالي.', 'err.password_change_required': 'يجب تغيير كلمة المرور أولًا.',
    'err.bad_origin': 'طلب غير مسموح.', 'err.conflict': 'تعارض في البيانات.',
  },
  en: {
    'nav.home': 'Home', 'nav.news': 'News', 'nav.gang': 'The Gang', 'nav.shop': 'Shop', 'nav.sell': 'We Buy', 'nav.join': 'Join Us',
    'nav.menu': 'Menu', 'nav.close': 'Close', 'nav.main': 'Main navigation',
    'lang.label': 'Language', 'lang.ar': 'العربية', 'lang.en': 'English',
    'music.title': 'Site music', 'music.play': 'Play', 'music.pause': 'Pause', 'music.mute': 'Mute', 'music.unmute': 'Unmute', 'music.volume': 'Volume',
    'common.skip': 'Skip to content', 'common.loading': 'Loading…', 'common.retry': 'Try again',
    'common.readMore': 'Read more', 'common.viewAll': 'View all', 'common.back': 'Back', 'common.sc': 'SC',
    'common.currency': 'SCRAP Coins', 'common.newTab': '(opens in a new tab)',
    'err.load': "Couldn't load the content. Check your connection and try again.",
    'home.cta.join': 'Join the community', 'home.cta.shop': 'Browse the shop', 'home.scroll': 'Scroll',
    'home.crew.title': 'The Crew', 'home.news.title': 'Latest News', 'home.shop.title': 'Featured Arsenal',
    'news.title': 'News & Announcements', 'news.pinned': 'Pinned', 'news.loadMore': 'Load more',
    'news.empty': 'No news yet.', 'news.back': 'Back to news', 'news.more': 'More news',
    'gang.title': 'The Crew', 'gang.empty': 'No members to show yet.',
    'shop.title': 'Armory Shop', 'shop.search': 'Search items…', 'shop.all': 'All', 'shop.categories': 'Categories',
    'shop.sort': 'Sort', 'shop.sort.new': 'Newest', 'shop.sort.price_asc': 'Price: low to high',
    'shop.sort.price_desc': 'Price: high to low', 'shop.sort.rarity': 'Rarest first', 'shop.sort.name': 'Name (A-Z)',
    'shop.rarityAll': 'All rarities', 'shop.count': '{n} items', 'shop.soon': 'The shop opens soon', 'shop.empty': 'No items match your search.',
    'shop.notice': 'All items are fictional and for in-game use only.',
    'rarity.common': 'Common', 'rarity.uncommon': 'Uncommon', 'rarity.rare': 'Rare', 'rarity.epic': 'Epic',
    'rarity.legendary': 'Legendary',
    'stat.power': 'Power', 'stat.speed': 'Speed', 'stat.range': 'Range', 'stat.control': 'Control',
    'product.price': 'Price', 'product.stats': 'Stats', 'product.category': 'Category',
    'product.rarity': 'Rarity', 'product.virtual': 'Virtual in-game item',
    'product.get': 'Get it in-game', 'product.related': 'Related items', 'product.back': 'Back to shop',
    'join.title': 'Join SCRAP', 'join.lead': "Send your application and we'll review it within a few days.",
    'join.gamertag': 'Gamertag', 'join.discord': 'Discord handle (optional)',
    'join.message': 'Tell us about yourself (optional)', 'join.submit': 'Send application', 'join.sending': 'Sending…',
    'join.success': "Application received! We'll contact you soon.", 'join.or': 'or', 'join.discordBtn': 'Enter the Discord server',
    'join.hint.gamertag': '2 to 40 characters',
    'e404.title': 'Lost in the scrapyard?', 'e404.text': "The page you're looking for doesn't exist or has moved.",
    'e404.home': 'Back to home',
    'footer.links': 'Links', 'footer.social': 'Follow us',
    'err.required_field': 'This field is required.', 'err.too_long': 'The text is too long.',
    'err.too_many_requests': 'Too many requests. Try again later.', 'err.too_many_attempts': 'Too many attempts. Wait a few minutes and try again.',
    'err.network_error': "Couldn't reach the server.", 'err.server_error': 'Server error. Please try again later.',
    'err.invalid_field': 'Invalid value.', 'err.invalid_credentials': 'Wrong username or password.',
    'err.unauthorized': 'Session expired. Please sign in again.', 'err.bad_csrf': 'Your session expired. Reload the page.',
    'err.forbidden': "You don't have permission for this action.", 'err.not_found': 'Not found.',
    'err.weak_password': 'Weak password: at least 10 characters with letters and numbers.',
    'err.wrong_password': 'The current password is incorrect.', 'err.category_in_use': "Can't delete a category that still has products.",
    'err.video_too_large': 'Video is too large (40 MB max). Compress it or upload to YouTube and paste the link.', 'err.unsupported_video': 'Unsupported video type (MP4 or WEBM).',
    'err.media_in_use': 'This image is used in your content.', 'err.unsupported_image': 'Unsupported image type (PNG, JPG, WEBP or GIF).',
    'err.file_too_large': 'The file is larger than 5 MB.', 'err.empty_file': 'The file is empty.',
    'err.invalid_url': 'Invalid link (must start with http or https).', 'err.invalid_image': 'Invalid image path.',
    'err.out_of_range': 'Value out of the allowed range.', 'err.username_taken': 'That username is already taken.',
    'err.cannot_delete_self': "You can't delete your own account.", 'err.password_change_required': 'You must change your password first.',
    'err.bad_origin': 'Request not allowed.', 'err.conflict': 'Data conflict.',
  },
};

let lang = LANGS.includes(document.documentElement.lang) ? document.documentElement.lang : DEFAULT_LANG;
const listeners = new Set();

export const getLang = () => lang;
export const otherLang = () => (lang === 'ar' ? 'en' : 'ar');
export const isRtl = () => lang === 'ar';

/** Register extra strings (used by the admin panel). */
export function addStrings(extra) {
  for (const l of LANGS) Object.assign(STR[l], extra[l] || {});
}

export function t(key, vars) {
  let s = STR[lang][key] ?? STR.en[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
  return s;
}

/** Localised field of a data row: L(row, 'title') -> row.title_ar / row.title_en with fallback. */
export function L(row, field) {
  if (!row) return '';
  return row[`${field}_${lang}`] || row[`${field}_${otherLang()}`] || '';
}

/** Localised setting value. */
export function S(settings, key) {
  const v = settings && settings[key];
  if (!v) return '';
  return v[lang] || v[otherLang()] || '';
}

export function errorText(e) {
  const key = 'err.' + (e && e.code ? e.code : 'server_error');
  const s = STR[lang][key];
  return s || (e && e.message) || t('err.server_error');
}

export function applyStatic(root = document) {
  root.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
  root.querySelectorAll('[data-i18n-attr]').forEach((el) => {
    for (const pair of el.dataset.i18nAttr.split(';')) {
      const [attr, key] = pair.split(':');
      if (attr && key) el.setAttribute(attr.trim(), t(key.trim()));
    }
  });
}

function persist(l) {
  try { localStorage.setItem(KEY, l); } catch (e) { /* private mode */ }
  document.cookie = `${KEY}=${l}; Max-Age=31536000; Path=/; SameSite=Lax${location.protocol === 'https:' ? '; Secure' : ''}`;
}

export function setLang(l, { save = true } = {}) {
  if (!LANGS.includes(l)) return;
  const changed = l !== lang;
  lang = l;
  const root = document.documentElement;
  root.lang = l;
  root.dir = l === 'ar' ? 'rtl' : 'ltr';
  if (save) persist(l);
  applyStatic();
  if (changed) listeners.forEach((fn) => fn(l));
}

export const onLangChange = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };

/** Call once at startup: honours ?lang=, then the saved choice, then the server-rendered default. */
export function initLang() {
  const q = new URLSearchParams(location.search).get('lang');
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) { /* ignore */ }
  const wanted = LANGS.includes(q) ? q : LANGS.includes(saved) ? saved : lang;
  setLang(wanted, { save: true });
  if (q) {
    const u = new URL(location.href);
    u.searchParams.delete('lang');
    history.replaceState(history.state, '', u.pathname + u.search + u.hash);
  }
}

const dateOpts = { year: 'numeric', month: 'long', day: 'numeric' };
export function fmtDate(ts) {
  const locale = lang === 'ar' ? 'ar-u-nu-latn-ca-gregory' : 'en-GB';
  return new Intl.DateTimeFormat(locale, dateOpts).format(new Date(ts * 1000));
}
export const fmtNum = (n) => new Intl.NumberFormat('en-US').format(n);
