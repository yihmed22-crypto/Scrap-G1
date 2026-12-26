/* SCRAP admin panel (bilingual). Schema-driven CRUD for news, members, products, categories. */
import { h, $, clear, icon, safeImg } from '/assets/js/util.js';
import { t, L, addStrings, getLang, setLang, onLangChange, initLang, errorText, fmtDate, fmtNum } from '/assets/js/i18n.js';

/* ------------------------------------------------------------------ strings */
const A = {
  'a.login': ['تسجيل دخول المسؤول', 'Admin sign in'], 'a.username': ['اسم المستخدم', 'Username'], 'a.password': ['كلمة المرور', 'Password'],
  'a.signin': ['دخول', 'Sign in'], 'a.signout': ['تسجيل الخروج', 'Sign out'], 'a.viewsite': ['عرض الموقع', 'View site'],
  'a.dashboard': ['لوحة المعلومات', 'Dashboard'], 'a.news': ['الأخبار', 'News'], 'a.members': ['أعضاء العصابة', 'Members'],
  'a.products': ['المنتجات', 'Products'], 'a.buylist': ['قائمة الشراء', 'Buy list'], 'a.guarantees': ['ضمان المتجر', 'Shop guarantee'], 'a.buyerName': ['اسم المشتري', 'Buyer name'], 'a.itemName': ['الطلب (اسم المنتج)', 'Order (item)'], 'a.clip': ['فيديو الضمان', 'Guarantee video'], 'a.uploadVideo': ['رفع فيديو', 'Upload video'], 'a.videoUploaded': ['تم رفع الفيديو ✓', 'Video uploaded ✓'], 'a.videoHint': ['ارفع فيديو MP4 أو WEBM حتى 40 ميغابايت، أو الصق رابط يوتيوب أو فيميو.', 'Upload an MP4 or WEBM up to 40 MB, or paste a YouTube or Vimeo link.'], 'a.proofImg': ['صورة الغلاف', 'Cover image'], 'a.selloffers': ['عروض البيع', 'Sell offers'],
  'a.accounts': ['المستخدمون', 'Users'], 'a.seclog': ['سجل الدخول والأمان', 'Login & security log'], 'a.account': ['الحساب', 'Account'],
  'a.accountsCount': ['عدد الحسابات', 'Accounts'], 'a.online': ['متصل الآن', 'Online now'], 'a.offline': ['غير متصل', 'Offline'], 'a.failed24': ['دخول فاشل (24 ساعة)', 'Failed logins (24h)'],
  'a.search': ['بحث...', 'Search...'], 'a.allStatuses': ['كل الحالات', 'All statuses'], 'as.active': ['فعّال', 'Active'], 'as.disabled': ['موقوف', 'Suspended'], 'as.banned': ['محظور', 'Banned'],
  'a.created': ['تاريخ التسجيل', 'Registered'], 'a.logins': ['مرات الدخول', 'Logins'], 'a.sessions': ['جلسات مفتوحة', 'Open sessions'], 'a.selloffers2': ['عروض البيع', 'Sell offers'],
  'a.recentLogins': ['آخر محاولات الدخول', 'Recent login attempts'], 'a.unlock': ['فك القفل', 'Unlock'], 'a.confirmResetPw': ['بدك تعمل كلمة سر مؤقتة وتطلّع الحساب من كل الأجهزة؟', 'Create a temporary password and sign the account out everywhere?'],
  'a.tempPw': ['كلمة السر المؤقتة (انسخها وابعتها له، ما رح تظهر مرة تانية)', 'Temporary password (copy it and send it; it will not be shown again)'], 'a.lastSeen': ['آخر ظهور', 'Last seen'], 'a.view': ['عرض', 'View'],
  'a.noAccounts': ['ما في حسابات.', 'No accounts.'], 'a.all': ['الكل', 'All'], 'a.kind': ['النوع', 'Type'], 'a.kindAdmin': ['أدمن', 'Admin'], 'a.kindAccount': ['زائر', 'Visitor'],
  'a.failedOnly': ['الفاشلة فقط', 'Failed only'], 'a.okOnly': ['الناجحة فقط', 'Successful only'], 'a.device': ['الجهاز', 'Device'],
  'a.secretSaved': ['محفوظ (اتركه فاضي لو ما بدك تغيّره)', 'Saved (leave empty to keep it)'], 'a.tsOn': ['Turnstile شغّال على التسجيل والدخول', 'Turnstile is active on sign-up and login'],
  'a.tsOff': ['Turnstile مطفي', 'Turnstile is off'], 'a.tsTest': ['فحص الاتصال والمفتاح', 'Test connection and key'], 'a.tsClear': ['إيقاف ومسح المفاتيح', 'Turn off and clear keys'],
  'a.tsHelp': ['كابتشا مجانية من Cloudflare. أنشئ Widget من لوحة Cloudflare (Turnstile) وضيف g1.pythonanywhere.com كـHostname، وبعدين الصق المفتاحين هون.', 'Free CAPTCHA from Cloudflare. Create a widget in the Cloudflare dashboard (Turnstile), add your site hostname, then paste both keys here.'],
  'a.tsTestOk': ['الاتصال شغّال والمفتاح صح', 'Connection works and the secret key is valid'], 'a.tsBadSecret': ['الاتصال شغّال بس الـSecret غلط', 'Connected, but the secret key is wrong'],
  'a.tsUnreachable': ['السيرفر ما قدر يوصل لـCloudflare (ممكن الاستضافة المجانية بتمنع). بهالحالة الكابتشا ما بتوقف حدا وبينسجّل بالسجل.', 'The server could not reach Cloudflare (a free host may block it). In that case the CAPTCHA lets requests through and logs it.'],
  's.marquee_on': ['إظهار الشريط المتحرك تحت البداية', 'Show the scrolling banner'], 's.marquee_text': ['نص الشريط (فاضي = الافتراضي)', 'Banner text (empty = default)'],
  's.music_on': ['تشغيل زر الموسيقى بالموقع', 'Show the music button'],
  's.login_required': ['إجبار تسجيل الدخول لعمل طلب أو عرض بيع', 'Require login to order or sell'],
  'a.seller': ['البايع', 'Seller'], 'a.item': ['المادة', 'Item'], 'a.askPrice': ['السعر المطلوب', 'Asking price'], 'a.categories': ['التصنيفات', 'Categories'], 'a.applications': ['طلبات الانضمام', 'Applications'],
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
  'a.icon': ['الأيقونة', 'Icon'], 'a.category': ['التصنيف', 'Category'], 'a.price': ['السعر', 'Price'],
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
  'a.pages': ['الصفحات', 'Pages'], 'a.orders': ['الطلبات', 'Orders'], 'a.design': ['التصميم والمعاينة', 'Design & preview'], 'a.discord': ['ديسكورد', 'Discord'],
  'a.roles': ['الرتب والصلاحيات', 'Ranks & permissions'], 'a.audit': ['سجل التعديلات', 'Edit log'], 'a.backup': ['النسخ الاحتياطي', 'Backup & restore'],
  'a.preview': ['معاينة الموقع', 'Preview site'], 'a.publish': ['نشر التغييرات', 'Publish changes'], 'a.discard': ['تجاهل المسودة', 'Discard draft'],
  'a.pending': ['تغييرات غير منشورة', 'unpublished changes'], 'a.nopending': ['كل شيء منشور', 'Everything is live'], 'a.autosaved': ['حُفظ تلقائيًا كمسودة', 'Auto-saved as draft'],
  'a.published_ok': ['تم نشر التغييرات على الموقع', 'Changes are live on the site'], 'a.confirmPublish': ['نشر كل التغييرات المعلّقة على الموقع الآن؟', 'Publish all pending changes to the live site now?'],
  'a.confirmDiscard': ['تجاهل كل التغييرات غير المنشورة؟', 'Discard all unpublished changes?'], 'a.draftNote': ['التعديلات هنا تُحفظ كمسودة وتظهر في المعاينة فقط حتى تضغط «نشر التغييرات».', 'Edits here are saved as a draft and show in preview only until you press “Publish changes”.'],
  'a.publishAt': ['تاريخ ونظام النشر', 'Publish date'], 'a.publishAtHint': ['اتركه فارغًا للنشر فورًا. التواريخ المستقبلية تُجدول الخبر.', 'Leave empty to publish immediately. Future dates schedule the post.'],
  'a.video': ['رابط فيديو (يوتيوب / فيميو / mp4)', 'Video link (YouTube / Vimeo / mp4)'], 'a.inMenu': ['إظهار في القائمة العلوية', 'Show in top menu'], 'a.pageBodyHint': ['فقرات مفصولة بسطر فارغ. «## عنوان» لعنوان فرعي، و ![وصف](/uploads/…) لصورة.', 'Paragraphs separated by a blank line. “## Heading” for a subheading, ![alt](/uploads/…) for an image.'],
  'a.pageUrl': ['رابط الصفحة', 'Page URL'], 'a.buyer': ['المشتري', 'Buyer'], 'a.qty': ['الكمية', 'Qty'], 'a.product': ['المنتج', 'Product'], 'a.total': ['الإجمالي', 'Total'],
  'a.ticket': ['رابط التذكرة (ديسكورد)', 'Ticket link (Discord)'], 'a.adminNote': ['ملاحظة داخلية', 'Internal note'], 'a.note': ['ملاحظة المشتري', 'Buyer note'],
  'st.processing': ['قيد التنفيذ', 'Processing'], 'st.done': ['مكتمل', 'Done'], 'st.cancelled': ['ملغي', 'Cancelled'],
  'a.visitsToday': ['زيارات اليوم', 'Visits today'], 'a.uniques7': ['زوار فريدون (7 أيام)', 'Unique visitors (7d)'], 'a.views7': ['مشاهدات (7 أيام)', 'Views (7d)'], 'a.viewsTotal': ['إجمالي المشاهدات', 'Total views'],
  'a.newOrders': ['طلبات جديدة', 'New orders'], 'a.revenue': ['إيرادات مكتملة', 'Completed revenue'], 'a.pagesCount': ['الصفحات', 'Pages'], 'a.last14': ['المشاهدات آخر 14 يومًا', 'Views, last 14 days'],
  'a.topPages': ['أكثر الصفحات زيارة (7 أيام)', 'Top pages (7d)'], 'a.topProducts': ['أكثر المنتجات طلبًا', 'Most ordered products'], 'a.latestOrders': ['آخر الطلبات', 'Latest orders'], 'a.activity': ['آخر النشاطات والتعديلات', 'Recent activity'],
  'a.by': ['بواسطة', 'by'], 'a.undo': ['تراجع', 'Undo'], 'a.undone': ['تم التراجع', 'Undone'], 'a.confirmUndo': ['التراجع عن هذا التعديل؟', 'Undo this change?'], 'a.entity': ['العنصر', 'Item'], 'a.action': ['الإجراء', 'Action'], 'a.user': ['المستخدم', 'User'],
  'ac.create': ['إضافة', 'Created'], 'ac.update': ['تعديل', 'Updated'], 'ac.delete': ['حذف', 'Deleted'], 'ac.publish': ['نشر', 'Published'], 'ac.discard': ['تجاهل مسودة', 'Discarded draft'], 'ac.undo': ['تراجع', 'Undo'], 'ac.backup': ['نسخ احتياطي', 'Backup'], 'ac.restore': ['استعادة', 'Restore'],
  'a.backupTitle': ['نسخة احتياطية كاملة', 'Full backup'], 'a.backupText': ['تنزيل ملف zip يحوي كل المحتوى والإعدادات والصور (بدون كلمات المرور وبدون رابط الويب هوك).', 'Download a zip with all content, settings and images (no passwords, no webhook URL).'],
  'a.download': ['تنزيل نسخة', 'Download backup'], 'a.restoreTitle': ['استعادة من نسخة', 'Restore from backup'], 'a.restoreText': ['يستبدل المحتوى الحالي بمحتوى النسخة. تُحفظ نسخة أمان تلقائيًا قبل الاستعادة. حسابات المديرين لا تتغيّر.', 'Replaces current content with the backup. A safety copy is saved automatically first. Admin accounts are not changed.'],
  'a.restoreBtn': ['اختيار ملف واستعادة', 'Choose file & restore'], 'a.confirmRestore': ['سيتم استبدال محتوى الموقع الحالي بالنسخة. متابعة؟', 'Current site content will be replaced by the backup. Continue?'], 'a.restored': ['تمت الاستعادة', 'Restored'],
  'a.rolesHint': ['الرتب تحدد ما يستطيع كل مدير فعله. المالك يملك كل الصلاحيات دائمًا.', 'Ranks decide what each admin can do. The owner always has every permission.'], 'a.newRole': ['رتبة جديدة', 'New rank'], 'a.permissions': ['الصلاحيات', 'Permissions'], 'a.usersCount': ['المستخدمون', 'Users'],
  'p.news': ['الأخبار', 'News'], 'p.pages': ['الصفحات', 'Pages'], 'p.members': ['الأعضاء', 'Members'], 'p.products': ['المتجر والتصنيفات', 'Shop & categories'], 'p.buylist': ['قائمة الشراء (نشتري)', 'Buy list (we buy)'], 'p.orders': ['الطلبات', 'Orders'], 'p.applications': ['طلبات الانضمام', 'Applications'], 'p.media': ['الصور', 'Media'],
  'p.settings': ['نصوص الموقع', 'Site texts'], 'p.design': ['التصميم', 'Design'], 'p.discord': ['ديسكورد', 'Discord'], 'p.publish': ['نشر التغييرات', 'Publish'], 'p.audit': ['السجل والتراجع', 'Log & undo'], 'p.backup': ['النسخ الاحتياطي', 'Backup'], 'p.users': ['إدارة المديرين', 'Manage admins'],
  'a.assignRole': ['الرتبة', 'Rank'], 'a.noRole': ['مدير (افتراضي)', 'Manager (default)'], 'a.setRole': ['تغيير الرتبة', 'Change rank'],
  'g.labels': ['أزرار وقوائم ونصوص', 'Buttons, menu & labels'], 'g.shopcfg': ['المتجر والطلبات', 'Shop & orders'], 'g.music': ['الموسيقى', 'Music'], 'g.marquee': ['الشريط المتحرك', 'Scrolling banner'],
  's.nav_home': ['قائمة: الرئيسية', 'Menu: Home'], 's.nav_news': ['قائمة: الأخبار', 'Menu: News'], 's.nav_gang': ['قائمة: العصابة', 'Menu: Gang'], 's.nav_shop': ['قائمة: المتجر', 'Menu: Shop'], 's.nav_join': ['قائمة: انضم', 'Menu: Join'],
  's.btn_hero_join': ['زر الانضمام الرئيسي', 'Main join button'], 's.btn_hero_shop': ['زر المتجر الرئيسي', 'Main shop button'], 's.btn_discord': ['زر ديسكورد', 'Discord button'], 's.btn_order': ['زر طلب المنتج', 'Order button'],
  's.nav_sell': ['قائمة: نشتري منكم', 'Menu: We buy'], 's.sell_intro': ['مقدمة صفحة نشتري منكم', 'We-buy page intro'],
  's.currency': ['اسم العملة (يظهر جنب السعر). اكتب - لإخفائها', 'Currency name (next to prices). Type - to hide it'],
  's.shop_soon': ['وضع "سيتم افتتاح المتجر قريباً" (يخفي المنتجات)', 'Shop "opening soon" mode (hides products)'], 's.shop_soon_text': ['نص "افتتاح قريباً"', '"Opening soon" text'],
  's.guarantee_title': ['عنوان قسم الضمان', 'Guarantee section title'], 's.guarantee_text': ['نص قسم الضمان', 'Guarantee section text'], 's.sell_box_title': ['عنوان قسم "بدك تبيعنا" بالمتجر', 'Shop "sell to us" box title'], 's.sell_box_text': ['نص قسم "بدك تبيعنا" بالمتجر', 'Shop "sell to us" box text'],
  's.shop_confirm_text': ['رسالة تأكيد الطلب للزائر', 'Order confirmation message'], 's.orders_enabled': ['تفعيل طلبات الشراء من الموقع', 'Enable orders on the site'],
  's.site_name': ['اسم الموقع', 'Site name'], 's.bg_color': ['لون الخلفية', 'Background colour'], 's.text_color': ['لون النص', 'Text colour'], 's.accent2_color': ['الأحمر الفاتح (التمرير)', 'Light accent (hover)'],
  's.font_ar': ['الخط العربي', 'Arabic font'], 's.font_en': ['الخط الإنجليزي', 'English font'], 's.content_width': ['عرض المحتوى (بكسل)', 'Content width (px)'],
  's.home_sections': ['أقسام الصفحة الرئيسية (رتّب وأخفِ)', 'Home sections (reorder & hide)'], 's.nav_items': ['عناصر القائمة العلوية (رتّب وأخفِ)', 'Top menu items (reorder & hide)'],
  's.announce_on': ['تفعيل شريط الإعلان', 'Show announcement bar'], 's.announce_text': ['نص الإعلان', 'Announcement text'], 's.announce_url': ['رابط الإعلان (اختياري)', 'Announcement link (optional)'],
  'g.identity': ['الهوية والألوان', 'Identity & colours'], 'g.fonts': ['الخطوط والمقاسات', 'Fonts & sizes'], 'g.layout': ['الأقسام والقوائم', 'Sections & menus'], 'g.announce': ['شريط الإعلانات', 'Announcement bar'],
  'sec.hero': ['القسم الرئيسي', 'Hero'], 'sec.about': ['من نحن', 'About'], 'sec.crew': ['العصابة', 'Crew'], 'sec.news': ['الأخبار', 'News'], 'sec.shop': ['المتجر', 'Shop'], 'sec.cta': ['شريط الانضمام', 'Join banner'],
  'nv.home': ['الرئيسية', 'Home'], 'nv.news': ['الأخبار', 'News'], 'nv.gang': ['العصابة', 'Gang'], 'nv.shop': ['المتجر', 'Shop'], 'nv.sell': ['نشتري منكم', 'We buy'], 'nv.join': ['انضم إلينا', 'Join us'],
  'a.default': ['(فارغ = الافتراضي)', '(empty = default)'], 'a.up': ['أعلى', 'Up'], 'a.down': ['أسفل', 'Down'], 'a.device': ['الجهاز', 'Device'], 'a.reloadPrev': ['تحديث المعاينة', 'Reload preview'], 'a.openPrev': ['فتح المعاينة بنافذة', 'Open preview in tab'],
  'ft.cairo': ['Cairo (الافتراضي)', 'Cairo (default)'], 'ft.system': ['خط النظام', 'System font'], 'ft.serif': ['Serif', 'Serif'], 'ft.rajdhani': ['Rajdhani (الافتراضي)', 'Rajdhani (default)'], 'ft.inter': ['Inter', 'Inter'], 'ft.mono': ['Mono', 'Monospace'],
  'a.webhook': ['رابط الويب هوك', 'Webhook URL'], 'a.webhookSet': ['الويب هوك محفوظ', 'Webhook saved'], 'a.webhookNone': ['لا يوجد ويب هوك', 'No webhook set'], 'a.webhookHint': ['من إعدادات القناة في ديسكورد ← التكاملات ← ويب هوك. لا يُعرض الرابط بعد الحفظ.', 'Discord channel settings → Integrations → Webhooks. The URL is never shown again after saving.'],
  'a.pubkey': ['مفتاح ديسكورد العام (للمتجر داخل ديسكورد)', 'Discord Public Key (for the in-Discord shop)'], 'a.pubkeyHint': ['من بوابة المطورين ← تطبيقك ← General Information ← Public Key. رابط نقطة التفاعلات: /api/discord/interactions', 'Developer Portal → your app → General Information → Public Key. Interactions endpoint: /api/discord/interactions'],
  'a.mention': ['معرّف رتبة للمنشن (اختياري)', 'Role ID to ping (optional)'], 'a.ticketChannel': ['اسم قناة التذاكر', 'Ticket channel name'], 'a.tplAr': ['قالب رسالة الطلب (عربي)', 'Order message template (Arabic)'], 'a.tplEn': ['قالب رسالة الطلب (إنجليزي)', 'Order message template (English)'],
  'a.tplHint': ['المتغيرات: {order_id} {product} {qty} {total} {buyer} {discord} {note}. اتركه فارغًا للقالب الافتراضي.', 'Variables: {order_id} {product} {qty} {total} {buyer} {discord} {note}. Leave empty for the default.'],
  'a.notifyOrders': ['إرسال الطلبات الجديدة إلى ديسكورد', 'Send new orders to Discord'], 'a.notifyApps': ['إرسال طلبات الانضمام إلى ديسكورد', 'Send join applications to Discord'],
  'a.clearWebhook': ['حذف الويب هوك', 'Remove webhook'], 'a.testHook': ['إرسال رسالة اختبار', 'Send test message'], 'a.testOk': ['وصلت رسالة الاختبار', 'Test message delivered'], 'a.lastStatus': ['آخر إرسال', 'Last delivery'],
  'a.discordNote': ['الربط يتم عبر ويب هوك: الموقع يرسل رسالة للقناة عند كل طلب. فتح قناة تذكرة تلقائيًا يحتاج بوت منفصل، لذلك الأدمن يلصق رابط التذكرة على الطلب.', 'The link works through a webhook: the site posts a message to your channel for every order. Auto-creating ticket channels needs a separate bot, so admins paste the ticket link on the order.'],
  'err.static_demo': ['لوحة الإدارة تعمل على السيرفر فقط، وهذه نسخة عرض ثابتة.', 'The admin panel needs the server version; this is a static preview.'],
  'err.reserved_slug': ['هذا الرابط محجوز للنظام.', 'This URL is reserved by the system.'], 'err.role_in_use': ['الرتبة مستخدمة من مديرين.', 'This rank is assigned to admins.'], 'err.invalid_backup': ['ملف النسخة غير صالح.', 'Invalid backup file.'],
  'err.not_undoable': ['لا يمكن التراجع عن هذا الإجراء.', 'This action cannot be undone.'], 'err.no_webhook': ['لا يوجد ويب هوك محفوظ.', 'No webhook saved.'], 'err.cannot_delete_owner': ['لا يمكن حذف المالك.', 'The owner cannot be deleted.'], 'err.orders_disabled': ['الطلبات متوقفة.', 'Orders are disabled.'],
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
/* [page, required permission | 'owner' | null] */
const NAV = [['dashboard'], ['news', 'news'], ['pages', 'pages'], ['members', 'members'], ['products', 'products'], ['buylist', 'products'], ['guarantees', 'products'], ['categories', 'products'], ['orders', 'orders'], ['selloffers', 'orders'], ['accounts', 'owner'], ['seclog', 'owner'], ['applications', 'applications'],
  ['media', 'media'], ['design', 'design'], ['settings', 'settings'], ['discord', 'discord'], ['roles', 'owner'], ['users', 'owner'], ['audit', 'audit'], ['backup', 'backup'], ['account']];
const allowed = (r) => !r || (r === 'owner' ? me.role === 'owner' : (me.perms || []).includes(r));
let pending = [];
let counts = {};

function shell(page, body) {
  const links = NAV.filter(([, r]) => allowed(r)).map(([k]) =>
    h('a', { href: '#/' + k, class: page === k ? 'is-active' : '', onclick: () => $('.shell') && $('.shell').classList.remove('nav-open') },
      h('span', null, t('a.' + k)), k === 'applications' && counts.applications_new ? h('span', { class: 'badge' }, counts.applications_new) : k === 'orders' && counts.orders_new ? h('span', { class: 'badge' }, counts.orders_new) : k === 'selloffers' && counts.selloffers_new ? h('span', { class: 'badge' }, counts.selloffers_new) : null));
  const sh = h('div', { class: 'shell' },
    h('aside', { class: 'side' }, h('div', { class: 'logo' }, h('img', { src: '/assets/art/logo.svg', alt: '' }), h('b', null, 'SCRAP')), links, h('div', { class: 'spacer' }),
      h('a', { href: '/', target: '_blank', rel: 'noopener' }, t('a.viewsite')),
      h('a', { href: '#', onclick: async (e) => { e.preventDefault(); try { await api('POST', '/api/admin/logout'); } catch (x) { /* ignore */ } showLogin(); } }, t('a.signout'))),
    h('main', { class: 'main' },
      h('div', { class: 'topbar' },
        h('button', { class: 'btn nav-toggle', type: 'button', 'aria-label': 'menu', onclick: () => sh.classList.toggle('nav-open') }, icon('menu')),
        h('h1', null, t('a.' + page)), publishBar(), h('span', { class: 'who' }, me.username), langMini()),
      body));
  app.replaceChildren(sh);
}


/* preview + publish controls shown in every page's top bar */
function publishBar() {
  const n = pending.length, can = (me.perms || []).includes('publish');
  const wrap = h('div', { class: 'pubbar' },
    h('a', { class: 'btn btn-sm', href: '/?preview=1', target: '_blank', rel: 'noopener' }, t('a.preview')),
    h('span', { class: 'pill ' + (n ? 'warn' : 'ok') }, n ? `${fmtNum(n)} ${t('a.pending')}` : t('a.nopending')));
  if (can && n) {
    wrap.append(h('button', { class: 'btn btn-sm btn-primary', type: 'button', onclick: async () => {
      if (!(await confirmBox(t('a.confirmPublish'), t('a.publish'), 'btn-primary'))) return;
      try { await api('POST', '/api/admin/publish'); pending = []; toast(t('a.published_ok')); route(); } catch (e) { fail(e); }
    } }, t('a.publish')), h('button', { class: 'btn btn-sm', type: 'button', onclick: async () => {
      if (!(await confirmBox(t('a.confirmDiscard'), t('a.discard')))) return;
      try { await api('POST', '/api/admin/discard'); pending = []; route(); } catch (e) { fail(e); }
    } }, t('a.discard')));
  }
  return wrap;
}
async function refreshPending() {
  if (!(me.perms || []).some((p) => p === 'settings' || p === 'design' || p === 'publish')) return;
  try { pending = (await api('GET', '/api/admin/settings')).pending; } catch (e) { /* no permission */ }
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
const confirmBox = (msg, label, cls = 'btn-danger') => new Promise((res) => {
  const m = modal(label || t('a.delete'), h('p', null, msg), (close) => [
    h('button', { class: 'btn', type: 'button', onclick: () => { close(); res(false); } }, t('a.cancel')),
    h('button', { class: 'btn ' + cls, type: 'button', onclick: () => { close(); res(true); } }, label || t('a.delete'))]);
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
  pair: (k, label, o = {}) => ({ k, type: 'pair', label, ...o }), image: (k, label = 'a.image') => ({ k, type: 'image', label }), video: (k, label) => ({ k, type: 'video', label }),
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
    case 'datetime': {
      const pad = (n) => String(n).padStart(2, '0');
      const toStr = (ts) => { if (!ts) return ''; const d = new Date(ts * 1000); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`; };
      const el = h('input', { ...common, type: 'datetime-local', value: toStr(value), dir: 'ltr' });
      return { el, get: (e) => (e.value ? Math.floor(new Date(e.value).getTime() / 1000) : 0) };
    }
    default: throw new Error(f.type);
  }
}

function imageField(f, value) {
  let cur = value || '';
  const prev = h('div', { class: 'prev' });
  const draw = () => { prev.replaceChildren(safeImg(cur) ? h('img', { src: cur, alt: '' }) : h('span', null, t('a.noImage'))); clr.hidden = !cur; };
  const clr = h('button', { class: 'btn btn-sm', type: 'button', onclick: () => { cur = ''; draw(); wrap.dispatchEvent(new Event('imgchange')); } }, t('a.clear'));
  const wrap = h('div', { class: 'imgpick' }, prev, h('div', { style: { display: 'flex', gap: '.5rem', flexWrap: 'wrap' } },
    h('button', { class: 'btn btn-sm', type: 'button', onclick: () => mediaPicker((u) => { cur = u; draw(); wrap.dispatchEvent(new Event('imgchange')); }) }, t('a.choose')), clr));
  draw();
  return { wrap, get: () => cur };
}

/* video field: upload an mp4/webm (max 40 MB) or paste a YouTube / Vimeo link */
function videoField(f, value) {
  let cur = value || '';
  const msg = h('p', { class: 'msg-err', hidden: true }), state = h('p', { class: 'hint' });
  const link = h('input', { class: 'input', type: 'text', dir: 'ltr', maxlength: 300, placeholder: 'https://youtu.be/…' });
  const fileIn = h('input', { type: 'file', accept: 'video/mp4,video/webm', hidden: true });
  const upBtn = h('button', { class: 'btn btn-sm', type: 'button', onclick: () => fileIn.click() }, t('a.uploadVideo'));
  const clr = h('button', { class: 'btn btn-sm', type: 'button', onclick: () => { cur = ''; draw(); } }, t('a.clear'));
  const draw = () => { link.value = /^\/uploads\//.test(cur) ? '' : cur; state.textContent = /^\/uploads\//.test(cur) ? t('a.videoUploaded') : ''; clr.hidden = !cur; };
  link.addEventListener('input', () => { cur = link.value.trim(); clr.hidden = !cur; });
  fileIn.addEventListener('change', async () => {
    const file = fileIn.files[0]; if (!file) return;
    msg.hidden = true; upBtn.disabled = true; upBtn.textContent = t('a.uploading');
    try { const r = await api('POST', '/api/admin/media-video?name=' + encodeURIComponent(file.name), file, true); cur = r.url; draw(); }
    catch (e) { msg.textContent = errorText(e); msg.hidden = false; } finally { upBtn.disabled = false; upBtn.textContent = t('a.uploadVideo'); fileIn.value = ''; }
  });
  const wrap = h('div', { style: { display: 'grid', gap: '.5rem' } }, h('div', { style: { display: 'flex', gap: '.5rem', flexWrap: 'wrap' } }, upBtn, clr, fileIn),
    state, link, h('small', { class: 'hint' }, t('a.videoHint')), msg);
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
    if (f.type === 'note') { flush(); nodes.push(h('p', { class: 'hint' }, t(f.label))); continue; }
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
    if (f.type === 'video') { flush(); const vf = videoField(f, data[f.k]); getters[f.k] = vf.get; nodes.push(h('div', { class: 'field' }, h('label', null, t(f.label)), vf.wrap)); continue; }
    if (f.type === 'image') { flush(); const im = imageField(f, data[f.k]); getters[f.k] = im.get; nodes.push(h('div', { class: 'field' }, h('label', null, t(f.label)), im.wrap)); continue; }
    const inp = inputFor(f, data[f.k]);
    getters[f.k] = () => inp.get(inp.el);
    const node = inp.wrap || wrapField(t(f.label), inp.el, f.hint && t(f.hint));
    if (['int', 'select', 'bool', 'text', 'datetime'].includes(f.type) && !f.full) { if (!grid) { grid = h('div', { class: 'grid2' }); nodes.push(grid); } grid.append(node); }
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
      F.pair('body', 'a.body', { sub: { type: 'long', rows: 10, max: 20000 } }), F.image('image'), F.bool('pinned', 'a.pinned'), F.bool('published', 'a.published'),
      { k: 'publish_at', type: 'datetime', label: 'a.publishAt', hint: 'a.publishAtHint', full: true }],
  }),
  pages: () => crudPage({
    name: 'pages', defaults: { published: 1, sort_order: 0 },
    columns: [{ label: 'a.image', render: thumb }, { label: 'a.title', cls: 'title-cell', render: (r) => [nm(r, 'title'), h('span', { class: 'sub' }, '/p/' + r.slug)] },
      { label: 'a.order', render: (r) => r.sort_order },
      { label: 'a.status', render: (r) => [h('span', { class: 'pill ' + (r.published ? 'ok' : 'warn') }, t(r.published ? 'a.published' : 'a.draft')), r.in_menu ? h('span', { class: 'pill' }, '☰') : null,
        r.published ? h('a', { class: 'btn btn-sm', href: '/p/' + r.slug, target: '_blank', rel: 'noopener' }, t('a.viewsite')) : null] }],
    fields: () => [F.pair('title', 'a.title', { sub: { type: 'text', required: true, max: 200 } }), F.text('slug', 'a.pageUrl', { max: 60, dir: 'ltr', hint: 'a.slugHint' }),
      F.pair('body', 'a.body', { sub: { type: 'long', rows: 12, max: 40000 } }), { type: 'note', label: 'a.pageBodyHint' },
      F.image('image'), F.text('video_url', 'a.video', { max: 300, dir: 'ltr', full: true }), F.int('sort_order', 'a.order', { hi: 9999 }),
      F.bool('in_menu', 'a.inMenu'), F.bool('published', 'a.published')],
  }),
  buylist: () => crudPage({
    name: 'buylist', defaults: { active: 1, sort_order: 0, price: 100 },
    columns: [{ label: 'a.image', render: thumb }, { label: 'a.name', cls: 'title-cell', render: (r) => nm(r, 'name') },
      { label: 'a.price', render: (r) => fmtNum(r.price) }, { label: 'a.order', render: (r) => r.sort_order },
      { label: 'a.status', render: (r) => h('span', { class: 'pill ' + (r.active ? 'ok' : 'warn') }, t(r.active ? 'a.published' : 'a.draft')) }],
    fields: () => [F.pair('name', 'a.name', { sub: { type: 'text', required: true, max: 100 } }), F.pair('note', 'a.desc', { sub: { type: 'long', rows: 2, max: 500 } }),
      F.int('price', 'a.price', { hi: 100000000 }), F.int('sort_order', 'a.order', { hi: 9999 }), F.image('image'), F.bool('active', 'a.active')],
  }),
  guarantees: () => crudPage({
    name: 'guarantees', defaults: { active: 1, sort_order: 0 },
    columns: [{ label: 'a.image', render: thumb }, { label: 'a.buyerName', cls: 'title-cell', render: (r) => r.buyer },
      { label: 'a.itemName', render: (r) => nm(r, 'item') }, { label: 'a.clip', render: (r) => (r.video_url ? '▶' : '—') },
      { label: 'a.status', render: (r) => h('span', { class: 'pill ' + (r.active ? 'ok' : 'warn') }, t(r.active ? 'a.published' : 'a.draft')) }],
    fields: () => [F.text('buyer', 'a.buyerName', { required: true, max: 60 }), F.pair('item', 'a.itemName', { sub: { type: 'text', max: 100 } }),
      F.pair('note', 'a.desc', { sub: { type: 'long', rows: 2, max: 500 } }), F.video('video_url', 'a.clip'),
      F.image('image'), F.int('sort_order', 'a.order', { hi: 9999 }), F.bool('active', 'a.active')],
  }),
  orders: () => crudPage({
    name: 'orders', noCreate: true,
    columns: [{ label: '#', render: (r) => r.id }, { label: 'a.product', cls: 'title-cell', render: (r) => [nm(r, 'product_name'), h('span', { class: 'sub' }, `× ${r.qty}`)] },
      { label: 'a.buyer', render: (r) => [r.buyer, r.discord ? h('span', { class: 'sub' }, r.discord) : null] }, { label: 'a.account', render: (r) => r.account_name || '—' }, { label: 'a.total', render: (r) => fmtNum(r.price * r.qty) },
      { label: 'a.date', render: (r) => fmtDate(r.created_at) },
      { label: 'a.status', render: (r) => h('span', { class: 'pill ' + ({ new: 'warn', processing: '', done: 'ok', cancelled: 'bad' }[r.status]) }, t('st.' + r.status)) }],
    fields: () => [{ type: 'ro', k: 'product_name_en', label: 'a.product' }, { type: 'ro', k: 'account_name', label: 'a.account' }, { type: 'ro', k: 'buyer', label: 'a.buyer' }, { type: 'ro', k: 'discord', label: 'a.discord' }, { type: 'ro', k: 'note', label: 'a.note' },
      F.select('status', 'a.status', () => ['new', 'processing', 'done', 'cancelled'].map((x) => [x, t('st.' + x)])),
      F.text('ticket_url', 'a.ticket', { max: 300, dir: 'ltr', full: true }), F.long('admin_note', 'a.adminNote', { max: 1000, rows: 3 })],
  }),
  selloffers: () => crudPage({
    name: 'selloffers', noCreate: true,
    columns: [{ label: '#', render: (r) => r.id }, { label: 'a.item', cls: 'title-cell', render: (r) => [r.item, h('span', { class: 'sub' }, `× ${r.qty}`)] },
      { label: 'a.seller', render: (r) => [r.seller, r.discord ? h('span', { class: 'sub' }, r.discord) : null] }, { label: 'a.account', render: (r) => r.account_name || '—' }, { label: 'a.askPrice', render: (r) => fmtNum(r.price) },
      { label: 'a.date', render: (r) => fmtDate(r.created_at) },
      { label: 'a.status', render: (r) => h('span', { class: 'pill ' + ({ new: 'warn', processing: '', done: 'ok', cancelled: 'bad' }[r.status]) }, t('st.' + r.status)) }],
    fields: () => [{ type: 'ro', k: 'item', label: 'a.item' }, { type: 'ro', k: 'qty', label: 'a.qty' }, { type: 'ro', k: 'price', label: 'a.askPrice' }, { type: 'ro', k: 'account_name', label: 'a.account' }, { type: 'ro', k: 'seller', label: 'a.seller' },
      { type: 'ro', k: 'discord', label: 'a.discord' }, { type: 'ro', k: 'note', label: 'a.note' },
      F.select('status', 'a.status', () => ['new', 'processing', 'done', 'cancelled'].map((x) => [x, t('st.' + x)])),
      F.long('admin_note', 'a.adminNote', { max: 1000, rows: 3 })],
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
  const max = Math.max(1, ...s.series.map((x) => x.views));
  const chart = h('div', { class: 'bars', role: 'img', 'aria-label': t('a.last14') }, s.series.map((x) =>
    h('div', { class: 'bar-col', title: `${x.day}: ${x.views}` }, h('i', { style: { height: Math.max(3, Math.round(x.views / max * 100)) + '%' } }), h('small', null, x.day.slice(8)))));
  const list = (rows, cells) => rows.length ? h('div', { class: 'table-wrap' }, h('table', null, h('tbody', null, rows.map((r) => h('tr', null, cells(r).map((c) => h('td', null, c))))))) : h('p', { class: 'hint' }, t('a.empty'));
  const stp = (st) => h('span', { class: 'pill ' + ({ new: 'warn', processing: '', accepted: 'ok', done: 'ok', rejected: 'bad', cancelled: 'bad' }[st]) }, t('st.' + st));
  return h('div', null,
    h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, `${t('a.hello')}, ${me.username}`),
    h('div', { class: 'cards' }, card(s.visits_today, t('a.visitsToday'), '#/dashboard'), card(s.uniques_7d, t('a.uniques7'), '#/dashboard'), card(s.visits_7d, t('a.views7'), '#/dashboard'), card(s.visits_total, t('a.viewsTotal'), '#/dashboard'),
      card(s.orders_new, t('a.newOrders'), '#/orders'), card(s.accounts, t('a.accountsCount'), '#/accounts'), card(s.accounts_online, t('a.online'), '#/accounts'), card(s.failed_logins_24h, t('a.failed24'), '#/seclog'), card(s.applications_new, t('a.newApps'), '#/applications'), card(s.members, t('a.members'), '#/members'), card(s.products, t('a.products'), '#/products'),
      card(s.news, t('a.news'), '#/news'), card(s.pages, t('a.pagesCount'), '#/pages'), card(s.orders, t('a.orders'), '#/orders'), card(s.revenue_done, t('a.revenue'), '#/orders')),
    h('div', { class: 'panel', style: { marginBlockEnd: '1rem' } }, h('h2', null, t('a.last14')), chart),
    h('div', { class: 'grid2 dash2' },
      h('div', { class: 'panel' }, h('h2', null, t('a.topPages')), list(s.top_pages, (r) => [r.path, fmtNum(r.views)])),
      h('div', { class: 'panel' }, h('h2', null, t('a.topProducts')), list(s.top_products, (r) => [nm(r, 'product_name'), `× ${fmtNum(r.qty)}`])),
      h('div', { class: 'panel' }, h('h2', null, t('a.latestOrders')), list(s.latest_orders, (r) => [`#${r.id} ${nm(r, 'product_name')}`, r.buyer, stp(r.status)])),
      h('div', { class: 'panel' }, h('h2', null, t('a.latestApps')), list(s.latest_applications, (r) => [r.gamertag, fmtDate(r.created_at), stp(r.status)]))),
    h('div', { class: 'panel', style: { marginBlockStart: '1rem' } }, h('h2', null, t('a.activity')),
      list(s.activity, (r) => [fmtDate(r.created_at), r.username, `${t('ac.' + r.action)} · ${r.entity}`, r.label])));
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

/* ---- settings & design: one generic builder, auto-saves DRAFTS ---- */
const SET_GROUPS = [
  ['g.hero', [['hero_kicker', 'text'], ['hero_title', 'text'], ['hero_subtitle', 'long']]],
  ['g.about', [['about_title', 'text'], ['about_text', 'long'], ['about_text2', 'long'], ['value1_title', 'text'], ['value1_text', 'long'], ['value2_title', 'text'], ['value2_text', 'long'], ['value3_title', 'text'], ['value3_text', 'long'],
    ['stat1_value', 'plain'], ['stat1_label', 'text'], ['stat2_value', 'plain'], ['stat2_label', 'text'], ['stat3_value', 'plain'], ['stat3_label', 'text']]],
  ['g.intro', [['gang_intro', 'long'], ['news_intro', 'long'], ['shop_intro', 'long'], ['sell_intro', 'long'], ['join_title', 'text'], ['join_text', 'long']]],
  ['g.labels', [['nav_home', 'text'], ['nav_news', 'text'], ['nav_gang', 'text'], ['nav_shop', 'text'], ['nav_sell', 'text'], ['nav_join', 'text'], ['btn_hero_join', 'text'], ['btn_hero_shop', 'text'], ['btn_discord', 'text'], ['btn_order', 'text']]],
  ['g.shopcfg', [['currency', 'text'], ['shop_soon', 'bool'], ['shop_soon_text', 'long'], ['login_required', 'bool'], ['sell_box_title', 'text'], ['sell_box_text', 'long'], ['guarantee_title', 'text'], ['guarantee_text', 'long'], ['orders_enabled', 'bool'], ['shop_confirm_text', 'long']]],
  ['g.social', [['url_discord', 'url'], ['url_youtube', 'url'], ['url_x', 'url'], ['url_twitch', 'url']]],
  ['g.seo', [['site_tagline', 'text'], ['seo_description', 'long'], ['footer_text', 'long']]],
];
const DESIGN_GROUPS = [
  ['g.identity', [['site_name', 'plain'], ['logo_image', 'image'], ['accent_color', 'color'], ['accent2_color', 'color'], ['bg_color', 'color'], ['text_color', 'color'], ['hero_image', 'image'], ['page_bg_image', 'image'], ['og_image', 'image']]],
  ['g.fonts', [['font_ar', 'select:cairo,system,serif'], ['font_en', 'select:rajdhani,inter,system,mono'], ['content_width', 'num:900:1500'], ['smoke_intensity', 'range'], ['glow_intensity', 'range']]],
  ['g.layout', [['home_sections', 'order:hero,about,crew,news,shop,cta:sec'], ['nav_items', 'order:home,news,gang,shop,sell,join:nv']]],
  ['g.music', [['music_on', 'bool']]],
  ['g.marquee', [['marquee_on', 'bool'], ['marquee_text', 'text']]],
  ['g.announce', [['announce_on', 'bool'], ['announce_text', 'text'], ['announce_url', 'url']]],
];

/* builds fields from groups; calls onChange(key, value) on every edit */
function settingsBuilder(cur, groups, onChange) {
  const getters = {}, root = h('div');
  const plainVal = (k) => (cur[k] && (cur[k].en || cur[k].ar)) || '';
  for (const [gk, items] of groups) {
    const sec = h('div', { class: 'panel setting-block' }, h('h2', null, t(gk)));
    const grid = h('div', { style: { display: 'grid', gap: '1rem' } });
    for (const [k, kind0] of items) {
      const [kind, arg1, arg2] = kind0.split(':'); const label = t('s.' + k);
      const fire = () => onChange && onChange(k, getters[k]());
      if (kind === 'text' || kind === 'long') {
        const mk = (l) => { const el = kind === 'long' ? h('textarea', { class: 'input', rows: 3, maxlength: 2000 }) : h('input', { class: 'input', maxlength: 200 }); el.value = (cur[k] && cur[k][l]) || ''; el.dir = l === 'ar' ? 'rtl' : 'ltr'; el.lang = l; el.addEventListener('input', fire); return el; };
        const a = mk('ar'), e = mk('en'); getters[k] = () => ({ ar: a.value, en: e.value });
        grid.append(h('div', { class: 'pair' }, h('div', { class: 'field' }, h('label', null, label, h('span', { class: 'tagl' }, 'AR')), a), h('div', { class: 'field' }, h('label', null, label, h('span', { class: 'tagl' }, 'EN')), e)));
      } else if (kind === 'image') {
        const im = imageField({}, plainVal(k));
        getters[k] = im.get; im.wrap.addEventListener('imgchange', fire);
        grid.append(h('div', { class: 'field' }, h('label', null, label), im.wrap));
      } else if (kind === 'range') {
        const out = h('output', null, plainVal(k) || '60'), r = h('input', { type: 'range', min: 0, max: 100, value: plainVal(k) || 60, oninput: () => { out.textContent = r.value; fire(); } });
        getters[k] = () => r.value; grid.append(h('div', { class: 'field' }, h('label', null, label), h('div', { class: 'range-row' }, r, out)));
      } else if (kind === 'color') {
        let val = plainVal(k);
        const c = h('input', { class: 'input', type: 'color', value: /^#[0-9a-f]{6}$/i.test(val) ? val : ({ bg_color: '#07070a', text_color: '#f1f1f5', accent2_color: '#ff3b4e' }[k] || '#e10a22'), style: { maxWidth: '120px' },
          oninput: () => { val = c.value; fire(); } });
        const reset = h('button', { class: 'btn btn-sm', type: 'button', onclick: () => { val = ''; fire(); } }, t('a.clear'));
        getters[k] = () => val;
        grid.append(h('div', { class: 'field' }, h('label', null, label), h('div', { style: { display: 'flex', gap: '.5rem', alignItems: 'center' } }, c, reset, h('small', { class: 'hint' }, t('a.default')))));
      } else if (kind === 'select') {
        const sel = h('select', { class: 'input', style: { maxWidth: '280px' }, onchange: fire }, arg1.split(',').map((v) => h('option', { value: v }, t('ft.' + v))));
        sel.value = plainVal(k) || arg1.split(',')[0]; getters[k] = () => sel.value;
        grid.append(h('div', { class: 'field' }, h('label', null, label), sel));
      } else if (kind === 'num') {
        const i = h('input', { class: 'input', type: 'number', min: arg1, max: arg2, value: plainVal(k) || 1200, style: { maxWidth: '160px' }, oninput: fire });
        getters[k] = () => i.value; grid.append(h('div', { class: 'field' }, h('label', null, label), i));
      } else if (kind === 'bool') {
        const c = h('input', { type: 'checkbox', checked: (k === 'orders_enabled' || k === 'login_required' || k === 'music_on' || k === 'marquee_on') ? plainVal(k) !== '0' : plainVal(k) === '1', onchange: fire });
        getters[k] = () => c.checked; grid.append(h('label', { class: 'check' }, c, h('span', null, label)));
      } else if (kind === 'order') {
        const keys = arg1.split(','), pre = arg2; let list = [];
        const seen = new Set();
        for (const p of (plainVal(k) || '').split(',')) { const [n, f] = p.split(':'); if (keys.includes(n) && !seen.has(n)) { seen.add(n); list.push({ n, on: f !== '0' }); } }
        for (const n of keys) if (!seen.has(n)) list.push({ n, on: true });
        const box = h('ol', { class: 'orderlist' });
        const draw = () => box.replaceChildren(...list.map((it, i) => h('li', null,
          h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: it.on, onchange: (e) => { it.on = e.target.checked; fire(); } }), h('span', null, t(`${pre}.${it.n}`))),
          h('span', { class: 'mv' }, h('button', { class: 'btn btn-sm', type: 'button', disabled: i === 0, 'aria-label': t('a.up'), onclick: () => { [list[i - 1], list[i]] = [list[i], list[i - 1]]; draw(); fire(); } }, '↑'),
            h('button', { class: 'btn btn-sm', type: 'button', disabled: i === list.length - 1, 'aria-label': t('a.down'), onclick: () => { [list[i + 1], list[i]] = [list[i], list[i + 1]]; draw(); fire(); } }, '↓')))));
        draw(); getters[k] = () => list.map((x) => `${x.n}:${x.on ? 1 : 0}`).join(',');
        grid.append(h('div', { class: 'field' }, h('label', null, label), box));
      } else {
        const i = h('input', { class: 'input', value: plainVal(k), dir: kind === 'url' ? 'ltr' : undefined, maxlength: kind === 'url' ? 300 : (k === 'site_name' ? 30 : 12), placeholder: kind === 'url' ? 'https://' : '', oninput: fire });
        getters[k] = () => i.value.trim(); grid.append(h('div', { class: 'field', style: { maxWidth: kind === 'url' ? 'none' : '300px' } }, h('label', null, label), i));
      }
    }
    sec.append(grid); root.append(sec);
  }
  return { root, getters, all: () => Object.fromEntries(Object.entries(getters).map(([k, g]) => [k, g()])) };
}

/* debounced draft saver with a visible status */
function autosaver() {
  const status = h('span', { class: 'hint autosave' }, ''); let timer = null; const dirty = {}; let inflight = Promise.resolve();
  const flush = () => {
    const body = { ...dirty }; for (const k of Object.keys(dirty)) delete dirty[k];
    if (!Object.keys(body).length) return inflight;
    status.textContent = t('a.saving');
    inflight = inflight.then(async () => {
      try { const d = await api('PUT', '/api/admin/settings', body); pending = d.pending; status.textContent = t('a.autosaved') + ' ✓'; updatePublishBar(); }
      catch (e) { status.textContent = ''; fail(e); }
    });
    return inflight;
  };
  return { status, flush, queue(k, v) { dirty[k] = v; status.textContent = '…'; clearTimeout(timer); timer = setTimeout(flush, 700); } };
}
function updatePublishBar() { const old = $('.pubbar'); if (old) old.replaceWith(publishBar()); }

async function settingsPage() {
  const cur = (await api('GET', '/api/admin/settings')).settings; const as = autosaver();
  const b = settingsBuilder(cur, SET_GROUPS, (k, v) => as.queue(k, v));
  const save = h('button', { class: 'btn btn-primary', type: 'button', onclick: async () => { save.disabled = true; await as.flush(); save.disabled = false; toast(t('a.saved')); } }, t('a.save'));
  return h('div', null, h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.draftNote')), b.root, h('div', { class: 'savebar' }, as.status, save));
}

/* design = controls + live preview iframe (postMessage for instant feedback, drafts auto-saved) */
async function designPage() {
  const cur = (await api('GET', '/api/admin/settings')).settings; const as = autosaver();
  const frame = h('iframe', { class: 'prev-frame', src: '/?preview=1', title: t('a.preview') });
  const live = {};  // keys changed this session, mirrored to the iframe instantly
  const post = () => { try { frame.contentWindow.postMessage({ type: 'scrap-preview', settings: live }, location.origin); } catch (e) { /* not loaded yet */ } };
  const toLive = (k, v) => { live[k] = (v && typeof v === 'object') ? v : { ar: String(v), en: String(v) }; if (typeof v === 'boolean') live[k] = { ar: v ? '1' : '', en: v ? '1' : '' }; };
  const b = settingsBuilder(cur, DESIGN_GROUPS, (k, v) => { as.queue(k, v); toLive(k, v); post(); });
  frame.addEventListener('load', () => { if (Object.keys(live).length) post(); });
  const dev = (w) => h('button', { class: 'btn btn-sm', type: 'button', onclick: () => { frame.style.width = w; } }, w === '100%' ? '🖥' : w === '820px' ? '▭' : '📱');
  const bar = h('div', { class: 'toolbar' }, h('span', { class: 'hint' }, t('a.device')), dev('100%'), dev('820px'), dev('390px'),
    h('button', { class: 'btn btn-sm', type: 'button', onclick: async () => { await as.flush(); frame.src = '/?preview=1'; } }, t('a.reloadPrev')), as.status);
  return h('div', { class: 'design-split' }, h('div', { class: 'design-controls' }, h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.draftNote')), b.root),
    h('div', { class: 'design-preview' }, bar, h('div', { class: 'frame-wrap' }, frame)));
}

/* discord: private settings (webhook is write-only) */
async function discordPage() {
  const d = await api('GET', '/api/admin/discord');
  const root = h('div'); const err = h('p', { class: 'msg-err', hidden: true });
  const inp = (v, o = {}) => h('input', { class: 'input', value: v || '', dir: 'ltr', ...o });
  const hook = inp('', { placeholder: d.webhook_set ? d.webhook_hint : 'https://discord.com/api/webhooks/…', autocomplete: 'off', type: 'password' });
  const mention = inp(d.discord_mention, { maxlength: 25 }), chan = inp(d.discord_ticket_channel, { maxlength: 60 }), pubkey = inp(d.discord_public_key, { maxlength: 64, placeholder: 'Public Key (64 hex)' });
  const mkT = (v, ph, l) => { const el = h('textarea', { class: 'input', rows: 5, placeholder: ph, dir: l === 'ar' ? 'rtl' : 'ltr' }); el.value = v || ''; return el; };
  const tAr = mkT(d.discord_template_ar, d.templates_default.ar, 'ar'), tEn = mkT(d.discord_template_en, d.templates_default.en, 'en');
  const nOrd = h('input', { type: 'checkbox', checked: d.discord_notify_orders !== '0' }), nApp = h('input', { type: 'checkbox', checked: d.discord_notify_applications === '1' });
  const status = h('p', { class: 'hint' }, `${t('a.lastStatus')}: ${d.last_status || '—'}`);
  const state = h('span', { class: 'pill ' + (d.webhook_set ? 'ok' : 'warn') }, d.webhook_set ? t('a.webhookSet') : t('a.webhookNone'));
  const reload = () => route();
  const save = h('button', { class: 'btn btn-primary', type: 'button', onclick: async () => {
    err.hidden = true;
    try { await api('PUT', '/api/admin/discord', { discord_webhook: hook.value.trim(), discord_mention: mention.value.trim(), discord_ticket_channel: chan.value.trim(), discord_public_key: pubkey.value.trim(), discord_template_ar: tAr.value, discord_template_en: tEn.value,
      discord_notify_orders: nOrd.checked, discord_notify_applications: nApp.checked }); toast(t('a.saved')); reload(); } catch (e) { err.textContent = errorText(e) + (e.data && e.data.field ? ` — ${e.data.field}` : ''); err.hidden = false; }
  } }, t('a.save'));
  const test = h('button', { class: 'btn', type: 'button', onclick: async () => { try { const r = await api('POST', '/api/admin/discord/test', { lang: getLang() }); r.ok ? toast(t('a.testOk')) : toast(r.status, 'err'); reload(); } catch (e) { fail(e); } } }, t('a.testHook'));
  const clear = h('button', { class: 'btn btn-danger', type: 'button', onclick: async () => { if (await confirmBox(t('a.confirmDelete'), t('a.clearWebhook'))) { try { await api('PUT', '/api/admin/discord', { clear_webhook: true }); reload(); } catch (e) { fail(e); } } } }, t('a.clearWebhook'));
  const fld = (l, n, hint) => h('div', { class: 'field' }, h('label', null, l), n, hint ? h('small', { class: 'hint' }, hint) : null);
  root.append(h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.discordNote')),
    h('div', { class: 'panel setting-block' }, h('h2', null, t('a.discord')), h('div', { style: { display: 'grid', gap: '1rem' } },
      h('div', null, state), fld(t('a.webhook'), hook, t('a.webhookHint')), fld(t('a.mention'), mention), fld(t('a.ticketChannel'), chan), fld(t('a.pubkey'), pubkey, t('a.pubkeyHint')),
      h('label', { class: 'check' }, nOrd, h('span', null, t('a.notifyOrders'))), h('label', { class: 'check' }, nApp, h('span', null, t('a.notifyApps'))))),
    h('div', { class: 'panel setting-block' }, h('div', { style: { display: 'grid', gap: '1rem' } }, fld(t('a.tplAr'), tAr, t('a.tplHint')), fld(t('a.tplEn'), tEn))),
    err, status, h('div', { class: 'savebar' }, d.webhook_set ? clear : null, d.webhook_set ? test : null, save));
  return root;
}

/* ranks (roles) and their permissions */
async function rolesPage() {
  const root = h('div'), list = h('div');
  const edit = async (r) => {
    const all = (await api('GET', '/api/admin/roles')).all;
    const ar = h('input', { class: 'input', dir: 'rtl', value: r ? r.name_ar : '' }), en = h('input', { class: 'input', dir: 'ltr', value: r ? r.name_en : '' });
    const boxes = all.map((p) => ({ p, el: h('input', { type: 'checkbox', checked: r ? r.permissions.includes(p) : false }) }));
    const err = h('p', { class: 'msg-err', hidden: true }); const save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
    const m = modal(t(r ? 'a.edit' : 'a.newRole'), h('div', { style: { display: 'grid', gap: '1rem' } },
      h('div', { class: 'pair' }, h('div', { class: 'field' }, h('label', null, t('a.name'), h('span', { class: 'tagl' }, 'AR')), ar), h('div', { class: 'field' }, h('label', null, t('a.name'), h('span', { class: 'tagl' }, 'EN')), en)),
      h('h3', { class: 'section-h' }, t('a.permissions')), h('div', { class: 'permgrid' }, boxes.map(({ p, el }) => h('label', { class: 'check' }, el, h('span', null, t('p.' + p))))), err),
      (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save], { wide: true });
    save.addEventListener('click', async () => {
      const body = { name_ar: ar.value, name_en: en.value, permissions: boxes.filter((x) => x.el.checked).map((x) => x.p) };
      try { await (r ? api('PUT', `/api/admin/roles/${r.id}`, body) : api('POST', '/api/admin/roles', body)); m.close(); toast(t('a.saved')); load(); } catch (e) { err.textContent = errorText(e); err.hidden = false; }
    });
  };
  root.append(h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.rolesHint')), h('div', { class: 'toolbar' }, h('button', { class: 'btn btn-primary', type: 'button', onclick: () => edit(null) }, '+ ', t('a.newRole'))), list);
  async function load() {
    const d = await api('GET', '/api/admin/roles');
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, h('th', null, t('a.name')), h('th', null, t('a.permissions')), h('th', null, t('a.usersCount')), h('th', { class: 'actions' }, t('a.actions')))),
      h('tbody', null, d.items.map((r) => h('tr', null, h('td', { class: 'title-cell' }, nm(r, 'name')), h('td', null, r.permissions.map((p) => h('span', { class: 'pill', style: { marginInlineEnd: '.25rem' } }, t('p.' + p)))), h('td', null, r.users),
        h('td', { class: 'actions' }, h('button', { class: 'btn btn-sm', type: 'button', onclick: () => edit(r) }, t('a.edit')),
          h('button', { class: 'btn btn-sm btn-danger', type: 'button', onclick: async () => { if (await confirmBox(t('a.confirmDelete'))) { try { await api('DELETE', `/api/admin/roles/${r.id}`); load(); } catch (e) { fail(e); } } } }, t('a.delete')))))))));
  }
  await load(); return root;
}

/* edit log with undo */
async function auditPage() {
  const root = h('div'), list = h('div');
  async function load() {
    const d = await api('GET', '/api/admin/audit?limit=150');
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, h('th', null, t('a.date')), h('th', null, t('a.user')), h('th', null, t('a.action')), h('th', null, t('a.entity')), h('th', { class: 'actions' }, t('a.actions')))),
      h('tbody', null, d.items.map((r) => h('tr', null, h('td', null, fmtDate(r.created_at)), h('td', null, r.username), h('td', null, h('span', { class: 'pill' }, t('ac.' + r.action))), h('td', { class: 'title-cell' }, `${r.entity}${r.label ? ' · ' + r.label : ''}`),
        h('td', { class: 'actions' }, r.undone ? h('span', { class: 'hint' }, t('a.undone')) : r.undoable ? h('button', { class: 'btn btn-sm', type: 'button', onclick: async () => {
          if (!(await confirmBox(t('a.confirmUndo'), t('a.undo'), 'btn-primary'))) return;
          try { await api('POST', `/api/admin/audit/${r.id}/undo`); toast(t('a.undone')); load(); } catch (e) { fail(e); } } }, t('a.undo')) : null)))))));
  }
  root.append(list); await load(); return root;
}

/* backup & restore */
async function backupPage() {
  const err = h('p', { class: 'msg-err', hidden: true }); const fileIn = h('input', { type: 'file', accept: '.zip,application/zip', hidden: true });
  fileIn.addEventListener('change', async () => {
    const f = fileIn.files[0]; fileIn.value = ''; if (!f) return;
    if (!(await confirmBox(t('a.confirmRestore'), t('a.restoreBtn'), 'btn-primary'))) return;
    err.hidden = true;
    try { await api('POST', '/api/admin/restore', f, true); toast(t('a.restored')); route(); } catch (e) { err.textContent = errorText(e); err.hidden = false; }
  });
  return h('div', { class: 'grid2' },
    h('div', { class: 'panel' }, h('h2', null, t('a.backupTitle')), h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.backupText')),
      h('a', { class: 'btn btn-primary', href: '/api/admin/backup', download: '' }, t('a.download'))),
    h('div', { class: 'panel' }, h('h2', null, t('a.restoreTitle')), h('p', { class: 'hint', style: { marginBlockEnd: '1rem' } }, t('a.restoreText')),
      h('button', { class: 'btn', type: 'button', onclick: () => fileIn.click() }, t('a.restoreBtn')), fileIn, err));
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
  const roles = (await api('GET', '/api/admin/roles')).items;
  const roleSel = (cur) => { const el = h('select', { class: 'input' }, h('option', { value: '' }, t('a.noRole')), roles.map((r) => h('option', { value: r.id }, nm(r, 'name')))); el.value = cur || ''; return el; };
  const add = h('button', { class: 'btn btn-primary', type: 'button', onclick: () => {
    const u = h('input', { class: 'input', dir: 'ltr', autocomplete: 'off' }), p = h('input', { class: 'input', type: 'password', dir: 'ltr', autocomplete: 'new-password' }), rs = roleSel(''), err = h('p', { class: 'msg-err', hidden: true });
    const save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
    const m = modal(t('a.newAdmin'), h('div', { style: { display: 'grid', gap: '1rem' } }, h('div', { class: 'field' }, h('label', null, t('a.username')), u), h('div', { class: 'field' }, h('label', null, t('a.password')), p, h('small', { class: 'hint' }, t('a.pwHint') + ' ' + t('a.usersHint'))),
      h('div', { class: 'field' }, h('label', null, t('a.assignRole')), rs), err), (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save]);
    save.addEventListener('click', async () => { try { await api('POST', '/api/admin/users', { username: u.value, password: p.value, role_id: rs.value || null }); m.close(); toast(t('a.saved')); load(); } catch (e) { err.textContent = errorText(e); err.hidden = false; } });
  } }, '+ ', t('a.newAdmin'));
  root.append(h('div', { class: 'toolbar' }, add), list);
  const rname = (u) => u.role === 'owner' ? t('a.owner') : (roles.find((r) => r.id === u.role_id) ? nm(roles.find((r) => r.id === u.role_id), 'name') : t('a.noRole'));
  async function load() {
    const d = await api('GET', '/api/admin/users');
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, h('th', null, t('a.username')), h('th', null, t('a.role')), h('th', null, t('a.lastLogin')), h('th', { class: 'actions' }, t('a.actions')))),
      h('tbody', null, d.items.map((u) => h('tr', null, h('td', { class: 'title-cell' }, u.username), h('td', null, h('span', { class: 'pill' }, rname(u))), h('td', null, u.last_login ? fmtDate(u.last_login) : '—'),
        h('td', { class: 'actions' },
          u.role === 'owner' ? null : h('button', { class: 'btn btn-sm', type: 'button', onclick: () => {
            const rs = roleSel(u.role_id), err = h('p', { class: 'msg-err', hidden: true }), save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
            const m = modal(t('a.setRole') + ': ' + u.username, h('div', { class: 'field' }, h('label', null, t('a.assignRole')), rs, err), (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save]);
            save.addEventListener('click', async () => { try { await api('PUT', `/api/admin/users/${u.id}`, { role_id: rs.value || null }); m.close(); toast(t('a.saved')); load(); } catch (e) { err.textContent = errorText(e); err.hidden = false; } });
          } }, t('a.setRole')),
          h('button', { class: 'btn btn-sm', type: 'button', onclick: () => {
            const p = h('input', { class: 'input', type: 'password', dir: 'ltr', autocomplete: 'new-password' }), err = h('p', { class: 'msg-err', hidden: true }), save = h('button', { class: 'btn btn-primary', type: 'button' }, t('a.save'));
            const m = modal(t('a.resetPw') + ': ' + u.username, h('div', { class: 'field' }, h('label', null, t('a.newPw')), p, h('small', { class: 'hint' }, t('a.pwHint')), err), (close) => [h('button', { class: 'btn', type: 'button', onclick: close }, t('a.cancel')), save]);
            save.addEventListener('click', async () => { try { await api('PUT', `/api/admin/users/${u.id}`, { password: p.value }); m.close(); toast(t('a.saved')); } catch (e) { err.textContent = errorText(e); err.hidden = false; } });
          } }, t('a.resetPw')), u.username === me.username || u.role === 'owner' ? null : h('button', { class: 'btn btn-sm btn-danger', type: 'button', onclick: async () => { if (await confirmBox(t('a.confirmDelete'))) { try { await api('DELETE', `/api/admin/users/${u.id}`); load(); } catch (e) { fail(e); } } } }, t('a.delete')))))))));
  }
  await load(); return root;
}

/* visitor accounts + security log (owner only) */
const dot = (on) => h('span', { class: 'pill ' + (on ? 'ok' : ''), title: on ? t('a.online') : '' }, on ? '● ' + t('a.online') : t('a.offline'));
const acctPill = (st) => h('span', { class: 'pill ' + ({ active: 'ok', disabled: 'warn', banned: 'bad' }[st] || '') }, t('as.' + st));
async function accountsPage() {
  const root = h('div'), list = h('div');
  const q = h('input', { class: 'input', type: 'search', placeholder: t('a.search'), autocomplete: 'off' });
  const sf = h('select', { class: 'input' }, h('option', { value: '' }, t('a.allStatuses')), ['active', 'disabled', 'banned'].map((x) => h('option', { value: x }, t('as.' + x))));
  let timer; const reload = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  q.addEventListener('input', reload); sf.addEventListener('change', load);
  root.append(h('div', { class: 'toolbar' }, q, sf), list);

  async function open(id) {
    const d = await api('GET', `/api/admin/accounts/${id}`);
    const note = h('textarea', { class: 'input', rows: 2, maxlength: 1000 }, d.admin_note || '');
    const st = h('select', { class: 'input' }, ['active', 'disabled', 'banned'].map((x) => h('option', { value: x }, t('as.' + x)))); st.value = d.status;
    const err = h('p', { class: 'msg-err', hidden: true }), tmp = h('p', { class: 'msg-ok', hidden: true, dir: 'ltr', style: { userSelect: 'all' } });
    const rows = (arr, cols) => arr.length ? h('div', { class: 'table-wrap' }, h('table', null, h('tbody', null, arr.map((r) => h('tr', null, cols(r).map((c) => h('td', null, c)))))))  : h('p', { class: 'hint' }, '—');
    const body = h('div', { style: { display: 'grid', gap: '1rem' } },
      h('p', null, `@${d.username} · ${d.display || ''} · ${d.discord || '—'}`),
      h('p', { class: 'hint' }, `${t('a.created')}: ${fmtDate(d.created_at)} · ${t('a.lastLogin')}: ${d.last_login ? fmtDate(d.last_login) : '—'} · ${t('a.logins')}: ${d.login_count} · IP: ${d.last_ip || '—'} · ${t('a.sessions')}: ${d.sessions}`),
      h('div', { class: 'field' }, h('label', null, t('a.status')), st), h('div', { class: 'field' }, h('label', null, t('a.adminNote')), note),
      h('h3', null, t('a.orders')), rows(d.orders, (r) => [`#${r.id}`, nm(r, 'product_name') + ' × ' + r.qty, t('st.' + r.status), fmtDate(r.created_at)]),
      h('h3', null, t('a.selloffers')), rows(d.offers, (r) => [`#${r.id}`, r.item + ' × ' + r.qty, t('st.' + r.status), fmtDate(r.created_at)]),
      h('h3', null, t('a.recentLogins')), rows(d.logins, (r) => [fmtDate(r.at), r.ip, h('span', { class: 'pill ' + (r.ok ? 'ok' : 'bad') }, r.reason)]),
      err, tmp);
    const mk = (label, cls, fn) => h('button', { class: 'btn ' + cls, type: 'button', onclick: async () => { err.hidden = true; try { await fn(); } catch (e) { err.textContent = errorText(e); err.hidden = false; } } }, label);
    const m = modal('@' + d.username, body, (close) => [
      mk(t('a.delete'), 'btn-danger', async () => { if (await confirmBox(t('a.confirmDelete'))) { await api('DELETE', `/api/admin/accounts/${id}`); close(); load(); } }),
      mk(t('a.unlock'), '', async () => { await api('PUT', `/api/admin/accounts/${id}`, { unlock: true }); toast(t('a.saved')); }),
      mk(t('a.resetPw'), '', async () => { if (!(await confirmBox(t('a.confirmResetPw'), t('a.resetPw'), 'btn-primary'))) return; const r = await api('POST', `/api/admin/accounts/${id}/password`); tmp.textContent = t('a.tempPw') + ': ' + r.password; tmp.hidden = false; }),
      mk(t('a.save'), 'btn-primary', async () => { await api('PUT', `/api/admin/accounts/${id}`, { status: st.value, admin_note: note.value }); toast(t('a.saved')); close(); load(); })], { wide: true });
    return m;
  }
  async function load() {
    const p = new URLSearchParams({ q: q.value.trim(), status: sf.value });
    const d = await api('GET', '/api/admin/accounts?' + p);
    const on = d.items.filter((r) => r.online).length;
    list.replaceChildren(h('p', { class: 'hint', style: { marginBlockEnd: '.6rem' } }, `${t('a.accountsCount')}: ${d.items.length} · ${t('a.online')}: ${on}`),
      h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, ['a.username', 'a.discord', 'a.status', 'a.orders', 'a.lastSeen', 'a.actions'].map((k) => h('th', { class: k === 'a.actions' ? 'actions' : '' }, t(k))))),
        h('tbody', null, d.items.length ? d.items.map((r) => h('tr', null,
          h('td', { class: 'title-cell' }, r.username, h('span', { class: 'sub' }, r.display || '')),
          h('td', null, r.discord || '—'), h('td', null, acctPill(r.status), ' ', r.online ? dot(true) : null),
          h('td', null, `${r.orders} / ${r.offers}`), h('td', null, r.last_seen ? fmtDate(r.last_seen) : '—'),
          h('td', { class: 'actions' }, h('button', { class: 'btn btn-sm', type: 'button', onclick: () => open(r.id).catch(fail) }, t('a.view'))))) : [h('tr', null, h('td', { colspan: 6, class: 'hint' }, t('a.noAccounts')))]))));
  }
  await load(); return root;
}
async function turnstileCard() {
  const c = await api('GET', '/api/admin/turnstile');
  const site = h('input', { class: 'input', dir: 'ltr', autocomplete: 'off', value: c.site_key, placeholder: '0x4AAAAAAA…' });
  const sec = h('input', { class: 'input', dir: 'ltr', type: 'password', autocomplete: 'new-password', placeholder: c.has_secret ? t('a.secretSaved') : 'Secret key' });
  const msg = h('p', { class: 'hint' }, c.enabled ? '✔ ' + t('a.tsOn') + (c.last ? ' · ' + c.last : '') : t('a.tsOff'));
  const err = h('p', { class: 'msg-err', hidden: true });
  const run = (fn) => async () => { err.hidden = true; try { await fn(); } catch (e) { err.textContent = errorText(e); err.hidden = false; } };
  return h('div', { class: 'panel', style: { marginBlockEnd: '1rem', display: 'grid', gap: '.8rem' } },
    h('h2', null, 'Cloudflare Turnstile'), h('p', { class: 'hint' }, t('a.tsHelp')),
    h('div', { class: 'field' }, h('label', null, 'Site key'), site), h('div', { class: 'field' }, h('label', null, 'Secret key'), sec), msg, err,
    h('div', { class: 'toolbar' },
      h('button', { class: 'btn btn-primary', type: 'button', onclick: run(async () => { await api('PUT', '/api/admin/turnstile', { site_key: site.value, secret: sec.value }); toast(t('a.saved')); route(); }) }, t('a.save')),
      h('button', { class: 'btn', type: 'button', onclick: run(async () => { const r = await api('POST', '/api/admin/turnstile/test'); msg.textContent = r.reachable ? (r.secret_ok ? '✔ ' + t('a.tsTestOk') : '✖ ' + t('a.tsBadSecret')) : '✖ ' + t('a.tsUnreachable'); }) }, t('a.tsTest')),
      c.has_secret || c.site_key ? h('button', { class: 'btn btn-danger', type: 'button', onclick: run(async () => { await api('PUT', '/api/admin/turnstile', { clear: true }); toast(t('a.saved')); route(); }) }, t('a.tsClear')) : null));
}
async function seclogPage() {
  const root = h('div'), list = h('div');
  const kind = h('select', { class: 'input' }, h('option', { value: '' }, t('a.all')), h('option', { value: 'admin' }, t('a.kindAdmin')), h('option', { value: 'account' }, t('a.kindAccount')));
  const res = h('select', { class: 'input' }, h('option', { value: '' }, t('a.all')), h('option', { value: '0' }, t('a.failedOnly')), h('option', { value: '1' }, t('a.okOnly')));
  kind.addEventListener('change', load); res.addEventListener('change', load);
  root.append(await turnstileCard(), h('div', { class: 'toolbar' }, kind, res), list);
  async function load() {
    const d = await api('GET', `/api/admin/security-log?kind=${kind.value}&ok=${res.value}`);
    list.replaceChildren(h('div', { class: 'table-wrap' }, h('table', null, h('thead', null, h('tr', null, ['a.date', 'a.kind', 'a.username', 'IP', 'a.status', 'a.device'].map((k) => h('th', null, k === 'IP' ? 'IP' : t(k))))),
      h('tbody', null, d.items.map((r) => h('tr', null, h('td', null, fmtDate(r.at)), h('td', null, h('span', { class: 'pill' }, t(r.kind === 'admin' ? 'a.kindAdmin' : 'a.kindAccount'))), h('td', null, r.username || '—'), h('td', { dir: 'ltr' }, r.ip),
        h('td', null, h('span', { class: 'pill ' + (r.ok ? 'ok' : 'bad') }, r.reason)), h('td', { class: 'hint' }, (r.ua || '').slice(0, 60))))))));
  }
  await load(); return root;
}

/* ------------------------------------------------------------------- router */
async function refreshCounts() { try { counts = await api('GET', '/api/admin/stats'); const b = $('.side .badge'); if (b) b.textContent = counts.applications_new; } catch (e) { /* ignore */ } }

async function route() {
  if (!me) return;
  let page = (location.hash.replace(/^#\/?/, '') || 'dashboard').split('/')[0];
  if (me.must_change) page = 'account';
  if (!NAV.some(([k, r]) => k === page && allowed(r))) page = 'dashboard';
  await refreshPending();
  shell(page, h('div', { class: 'loading' }, '…'));
  try {
    const view = await ({ dashboard, account: accountPage, media: mediaPage, settings: settingsPage, design: designPage, discord: discordPage, roles: rolesPage, audit: auditPage, backup: backupPage, users: usersPage, accounts: accountsPage, seclog: seclogPage }[page] || PAGES[page])();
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
