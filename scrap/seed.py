"""Initial bilingual content. Runs once, only when the database is empty."""
import time

from . import db

DAY = 86400

SETTINGS = {
    # key: (arabic, english)
    "hero_kicker": ("عصابة ألعاب · تأسست 2021", "GAMING GANG · EST. 2021"),
    "hero_title": ("نحن لا نلعب. نحن نسيطر.", "We don't play. We take over."),
    "hero_subtitle": (
        "SCRAP ليست مجرد عصابة داخل اللعبة. إنها عائلة من المقاتلين الذين يحوّلون الخردة إلى سلاح، والفوضى إلى خطة.",
        "SCRAP is more than an in-game gang. We're a family of fighters who turn junk into weapons and chaos into strategy."),
    "site_tagline": ("عصابة ألعاب إلكترونية", "Gaming Gang"),
    "about_title": ("من نحن", "Who we are"),
    "about_text": (
        "وُلدت SCRAP في ساحات الخردة المنسية، حيث لا قوانين ولا رحمة. بدأنا بأربعة لاعبين وسلاح مهترئ، واليوم نحن من أقوى العصابات حضورًا في عالم اللعبة.",
        "SCRAP was born in the forgotten scrapyards where there are no rules and no mercy. We started with four players and one battered weapon. Today we're one of the most feared gangs in the game world."),
    "about_text2": (
        "نؤمن بالولاء والعمل الجماعي والتفوق في كل معركة. من ينضم إلينا لا يبقى وحيدًا أبدًا.",
        "We believe in loyalty, teamwork and winning every fight. Whoever joins us is never alone again."),
    "value1_title": ("الولاء", "Loyalty"),
    "value1_text": ("لا أحد يُترك خلف الخط. ظهرك دائمًا مؤمَّن.", "No one gets left behind. Your back is always covered."),
    "value2_title": ("الذكاء التكتيكي", "Tactics"),
    "value2_text": ("كل معركة تبدأ بخطة، وكل خطة تنتهي بنصر.", "Every fight starts with a plan, every plan ends in a win."),
    "value3_title": ("صُنع من الخردة", "Built from Scrap"),
    "value3_text": ("نصنع أقوى العتاد من أبسط القطع.", "We forge the best gear from the humblest parts."),
    "stat1_value": ("120+", "120+"), "stat1_label": ("عضو نشط", "Active members"),
    "stat2_value": ("350", "350"), "stat2_label": ("حربًا منتصرة", "Wars won"),
    "stat3_value": ("4", "4"), "stat3_label": ("مواسم على القمة", "Seasons on top"),
    "gang_intro": (
        "تعرّف على الوجوه التي تقف خلف الأقنعة. لكل عضو دور، ولكل دور وزنه.",
        "Meet the faces behind the masks. Every member has a role, and every role carries weight."),
    "news_intro": (
        "آخر مستجدات العصابة: الإعلانات الرسمية وأخبار المواسم والفعاليات.",
        "The latest from the gang: official announcements, season news and events."),
    "shop_intro": (
        "ترسانة SCRAP من الأسلحة والعتاد الخيالي داخل اللعبة. جميع الأسعار بعملة SCRAP الافتراضية.",
        "SCRAP's arsenal of fictional in-game weapons and gear. All prices are in virtual SCRAP Coins."),
    "join_title": ("جاهز لارتداء القناع؟", "Ready to wear the mask?"),
    "join_text": (
        "باب التجنيد مفتوح للمقاتلين الجادين. قدّم طلبك وسنتواصل معك عبر ديسكورد.",
        "Recruitment is open for serious fighters. Send your application and we'll reach out on Discord."),
    "footer_text": (
        "© SCRAP. جميع العناصر والأسلحة في هذا الموقع خيالية ومخصصة للعبة فقط.",
        "© SCRAP. All items and weapons on this site are fictional and for in-game use only."),
    "seo_description": (
        "SCRAP عصابة ألعاب إلكترونية: أخبار وإعلانات، أعضاء العصابة، ومتجر لأسلحة وعتاد افتراضي خيالي. انضم إلى المجتمع الآن.",
        "SCRAP is a gaming gang: news and announcements, crew profiles, and a shop of fictional in-game weapons and gear. Join the community now."),
    # non-language settings (same value in both columns)
    "url_discord": ("https://discord.gg/g-1",) * 2, "url_youtube": ("", ""), "url_x": ("", ""), "url_twitch": ("", ""),
    "hero_image": ("/assets/art/hero-bg.svg",) * 2, "page_bg_image": ("", ""),
    "logo_image": ("", ""), "og_image": ("", ""),
    "smoke_intensity": ("60", "60"), "glow_intensity": ("60", "60"), "accent_color": ("#e10a22", "#e10a22"),
}

# slug, name, role_ar, role_en, bio_ar, bio_en
MEMBERS = [
    ("vanta", "G1", "الزعيم", "The Boss",
     "زعيم SCRAP وصاحب القرار الأخير. كلمته تُنفَّذ قبل أن تنتهي.",
     "Leader of SCRAP and the final word. His orders are carried out before he finishes speaking."),
    ("glitch", "؟؟؟", "المدير المجهول", "The Unknown Director",
     "لا أحد يعرف اسمه ولا وجهه. يدير كل شيء من الظل.",
     "No one knows his name or face. He runs everything from the shadows."),
    ("rust", "G2", "عضو", "Member",
     "من أعمدة العصابة، حاضر في كل مواجهة.",
     "A pillar of the crew, present in every fight."),
    ("cinder", "G4", "عضو", "Member",
     "من أعمدة العصابة، لا يتأخر عن النداء.",
     "A pillar of the crew, never late to the call."),
]

# slug, name_ar, name_en, icon
CATEGORIES = [
    ("materials", "المواد", "Materials", "chip"),
    ("weapons", "الأسلحة", "Weapons", "gun"),
    ("explosives", "المتفجرات والذخيرة", "Explosives & Ammo", "bolt"),
    ("armor", "الدروع", "Armor", "shield"),
    ("tools", "الأدوات", "Tools", "wheel"),
    ("bags", "الحقائب", "Bags", "mask"),
]

# slug, category, name_ar, name_en, rarity, price, (power, speed, range, control), featured, art kind,
# desc_ar, desc_en   (stats left at 0 = hidden on the product page; edit prices/stats from the admin panel)
PRODUCTS = [
    ("titanium-plate", "materials", "صفيحة تيتانيوم", "Titanium Plate", "rare", 800, (0, 0, 0, 0), 0, "png",
     "مادة صناعة أساسية لتصنيع الأسلحة والدروع.",
     "A core crafting material for weapons and armor."),
    ("battery", "materials", "بطارية", "Battery", "common", 150, (0, 0, 0, 0), 0, "png",
     "مادة صناعة تدخل في تصنيع الأدوات.",
     "A crafting material used to build gadgets."),
    ("motherboard-lv1", "materials", "لوحة الأم مستوى 1", "Motherboard Lv.1", "common", 300, (0, 0, 0, 0), 0, "png",
     "لوحة إلكترونية من المستوى الأول.",
     "A level 1 electronic board."),
    ("motherboard-lv2", "materials", "لوحة الأم مستوى 2", "Motherboard Lv.2", "uncommon", 900, (0, 0, 0, 0), 0, "png",
     "لوحة إلكترونية من المستوى الثاني.",
     "A level 2 electronic board."),
    ("motherboard-lv3", "materials", "لوحة الأم مستوى 3", "Motherboard Lv.3", "rare", 2400, (0, 0, 0, 0), 0, "png",
     "لوحة إلكترونية من المستوى الثالث.",
     "A level 3 electronic board."),
    ("fabric", "materials", "قماش", "Fabric", "common", 100, (0, 0, 0, 0), 0, "png",
     "قماش يدخل في تصنيع الدروع والأدوات.",
     "Fabric used to craft armor and gear."),
    ("metal-plate", "materials", "لوحة معدنية", "Metal Plate", "common", 250, (0, 0, 0, 0), 0, "png",
     "لوحة معدنية خفيفة للتصنيع.",
     "A light metal plate for crafting."),
    ("steel-plate", "materials", "اللوحة الفولاذية", "Steel Plate", "uncommon", 600, (0, 0, 0, 0), 0, "png",
     "لوحة فولاذية متينة للتصنيع.",
     "A sturdy steel plate for crafting."),
    ("92fs", "weapons", "92FS", "92FS", "uncommon", 3500, (0, 0, 0, 0), 1, "png",
     "مسدس خفيف مناسب للاشتباكات القريبة.",
     "A light sidearm for close-quarters fights."),
    ("uzi", "weapons", "أوزي", "Uzi", "rare", 6500, (0, 0, 0, 0), 1, "png",
     "رشاش صغير سريع الإطلاق.",
     "A compact, rapid-fire submachine gun."),
    ("g22", "weapons", "G22", "G22", "epic", 14000, (0, 0, 0, 0), 1, "png",
     "بندقية قنص بعيدة المدى بمنظار.",
     "A long-range scoped sniper rifle."),
    ("rpg", "weapons", "أر بي جي", "RPG", "legendary", 22000, (0, 0, 0, 0), 1, "png",
     "قاذفة صواريخ ثقيلة.",
     "A heavy rocket launcher."),
    ("rpg-ammo-box", "explosives", "صندوق ذخيرة آر بي جي", "RPG Ammo Box", "rare", 4000, (0, 0, 0, 0), 0, "png",
     "صندوق ذخيرة مخصص للقاذفة.",
     "An ammo crate for the RPG."),
    ("molotov", "explosives", "مولوتوف", "Molotov", "uncommon", 700, (0, 0, 0, 0), 0, "png",
     "زجاجة حارقة سريعة التحضير.",
     "A quick-to-make incendiary bottle."),
    ("shell-bomb", "explosives", "قنبلة الصدف", "Shell Bomb", "rare", 2800, (0, 0, 0, 0), 0, "png",
     "قنبلة يدوية بتصميم مميز.",
     "A hand-thrown bomb with a distinctive build."),
    ("smoke-grenade", "explosives", "قنبلة الدخان", "Smoke Grenade", "common", 500, (0, 0, 0, 0), 0, "png",
     "قنبلة تغطي المكان بالدخان للتمويه والانسحاب.",
     "Covers the area in smoke for cover and retreat."),
    ("vest", "armor", "سترة", "Vest", "common", 1200, (0, 0, 0, 0), 0, "png",
     "سترة واقية أساسية.",
     "A basic protective vest."),
    ("military-vest", "armor", "سترة عسكرية", "Military Vest", "uncommon", 3200, (0, 0, 0, 0), 0, "png",
     "سترة عسكرية بحماية أفضل.",
     "A military vest with better protection."),
    ("advanced-vest", "armor", "سترة متقدمة", "Advanced Vest", "rare", 7500, (0, 0, 0, 0), 0, "png",
     "أقوى السترات الواقية.",
     "The strongest protective vest."),
    ("basic-helmet", "armor", "خوذة بسيطة", "Basic Helmet", "common", 900, (0, 0, 0, 0), 0, "png",
     "خوذة تحمي الرأس.",
     "A helmet that protects the head."),
    ("advanced-lockpick", "tools", "أداة فتح الأقفال المتقدمة", "Advanced Lockpick", "rare", 4500, (0, 0, 0, 0), 0, "png",
     "أداة متقدمة لفتح الأقفال.",
     "An advanced tool for opening locks."),
    ("first-aid-kit", "tools", "مجموعة الإسعافات الأولية", "First Aid Kit", "uncommon", 1800, (0, 0, 0, 0), 0, "png",
     "حقيبة إسعافات أولية للعلاج السريع.",
     "A first aid kit for quick healing."),
    ("fluer", "tools", "فلوير", "Fluer", "common", 1000, (0, 0, 0, 0), 0, "png",
     "أداة صغيرة تُستخدم داخل اللعبة.",
     "A small in-game utility item."),
    ("luggage-bag", "bags", "حقيبة الأمتعة", "Luggage Bag", "uncommon", 1500, (0, 0, 0, 0), 0, "png",
     "حقيبة لحمل المزيد من الأغراض.",
     "A bag for carrying more items."),
]

# slug, title_ar, title_en, summary_ar, summary_en, body_ar, body_en, pinned, days_ago
NEWS = [
    ("season-5", "انطلاق الموسم الخامس: الخردة تشتعل", "Season 5 is live: The Scrapyard Burns",
     "خريطة جديدة، قواعد جديدة، ومكافآت ضخمة لأقوى العصابات. SCRAP جاهزة للهيمنة.",
     "A new map, new rules and huge rewards for the strongest gangs. SCRAP is ready to dominate.",
     "بدأ الموسم الخامس رسميًا، ومعه خريطة جديدة بالكامل تحمل اسم «المحرقة».\n\n"
     "التغييرات الرئيسية: مناطق سيطرة متحركة، نظام مكافآت أسبوعي للعصابات، وأسلحة جديدة قابلة للصناعة من الخردة.\n\n"
     "اجتماع الاستعداد الأول مساء الجمعة على ديسكورد. الحضور إلزامي لكل الأعضاء النشطين.",
     "Season 5 is officially live, with a completely new map called \"The Furnace\".\n\n"
     "Key changes: moving control zones, a weekly gang reward system, and new weapons you can craft from scrap.\n\n"
     "The first prep meeting is Friday evening on Discord. Attendance is mandatory for all active members.",
     1, 1),
    ("new-arsenal", "ترسانة جديدة تصل إلى المتجر", "A new arsenal hits the shop",
     "مدفع فويدلاين وخوذة الحاصد وعتاد أسطوري آخر أصبحت متاحة الآن.",
     "The Voidline Railgun, the Reaper Helm and more legendary gear are available now.",
     "أضفنا إلى المتجر دفعة جديدة من العتاد النادر، منها مدفع فويدلاين الأسطوري وخوذة الحاصد.\n\n"
     "الكميات الافتراضية غير محدودة، لكن العناصر الأسطورية ستبقى حصرية لمن يملك الرتبة المناسبة.",
     "We've added a new batch of rare gear to the shop, including the legendary Voidline Railgun and the Reaper Helm.\n\n"
     "Virtual stock is unlimited, but legendary items stay exclusive to members with the right rank.",
     0, 3),
    ("recruitment-open", "التجنيد مفتوح لفترة محدودة", "Recruitment is open for a limited time",
     "نبحث عن قنّاصين وسائقين ومحترفي دعم. قدّم طلبك الآن.",
     "We're looking for snipers, drivers and support specialists. Apply now.",
     "فتحنا باب الانضمام لمدة أسبوعين فقط. نبحث عن لاعبين ملتزمين يجيدون العمل الجماعي.\n\n"
     "المطلوب: حساب ديسكورد، اسم لاعب واضح، وخبرة لا تقل عن ثلاثة أشهر في اللعبة.",
     "Applications are open for two weeks only. We're looking for committed players who work well in a team.\n\n"
     "Requirements: a Discord account, a clear gamertag, and at least three months of experience in the game.",
     0, 6),
    ("grand-cup", "SCRAP تحصد بطولة الخردة الكبرى", "SCRAP wins the Grand Scrapyard Cup",
     "فوز تاريخي في النهائي بعد معركة استمرت ثلاث جولات.",
     "A historic win in the final after a three-round battle.",
     "حققنا لقب بطولة الخردة الكبرى بعد نهائي مشتعل استمر ثلاث جولات كاملة.\n\n"
     "شكرًا لكل عضو شارك أو شجّع. هذا الفوز لكم جميعًا.",
     "We took the Grand Scrapyard Cup after a blazing final that went the full three rounds.\n\n"
     "Thank you to every member who played or cheered. This win belongs to all of you.",
     0, 11),
    ("community-rules", "تحديث قواعد المجتمع", "Community rules update",
     "قواعد أوضح للتعامل داخل السيرفر وأثناء الفعاليات.",
     "Clearer rules for conduct on the server and during events.",
     "حدّثنا قواعد المجتمع لتكون أوضح وأعدل. أهم نقطة: الاحترام داخل العصابة وخارجها.\n\n"
     "راجع القواعد الجديدة في قناة الإعلانات على ديسكورد.",
     "We've updated the community rules to be clearer and fairer. The key point: respect, inside and outside the gang.\n\n"
     "Check the new rules in the announcements channel on Discord.",
     0, 20),
]

ART_DIR = "/assets/art"


def seed_if_empty():
    with db.tx():
        if db.scalar("SELECT COUNT(*) FROM settings") or db.scalar("SELECT COUNT(*) FROM categories"):
            return
        now = int(time.time())
        for k, (ar, en) in SETTINGS.items():
            db.execute("INSERT INTO settings(key,value_ar,value_en) VALUES(?,?,?)", (k, ar, en))
        for i, (slug, name, r_ar, r_en, b_ar, b_en) in enumerate(MEMBERS):
            db.execute(
                "INSERT INTO members(name,role_ar,role_en,bio_ar,bio_en,image,sort_order,active,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (name, r_ar, r_en, b_ar, b_en, f"{ART_DIR}/member-{slug}.svg", i + 1, 1, now))
        cat_ids = {}
        for i, (slug, n_ar, n_en, icon) in enumerate(CATEGORIES):
            cat_ids[slug] = db.execute(
                "INSERT INTO categories(slug,name_ar,name_en,icon,sort_order) VALUES(?,?,?,?,?)",
                (slug, n_ar, n_en, icon, i + 1))
        for i, p in enumerate(PRODUCTS):
            slug, cat, n_ar, n_en, rarity, price, st, feat, _kind, d_ar, d_en = p
            db.execute(
                "INSERT INTO products(slug,category_id,name_ar,name_en,desc_ar,desc_en,price,rarity,image,"
                "stat_power,stat_speed,stat_range,stat_control,featured,active,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)",
                (slug, cat_ids[cat], n_ar, n_en, d_ar, d_en, price, rarity, f"{ART_DIR}/item-{slug}.png",
                 *st, feat, now - i * 3600))
        for i, (slug, t_ar, t_en, s_ar, s_en, b_ar, b_en, pinned, days) in enumerate(NEWS):
            ts = now - days * DAY
            db.execute(
                "INSERT INTO news(title_ar,title_en,summary_ar,summary_en,body_ar,body_en,image,pinned,published,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,1,?,?)",
                (t_ar, t_en, s_ar, s_en, b_ar, b_en, f"{ART_DIR}/news-{i + 1}.svg", pinned, ts, ts))
