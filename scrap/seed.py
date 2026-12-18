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
    ("vanta", "VANTA", "الزعيم", "The Boss",
     "مؤسس SCRAP. هادئ حاد الذكاء، ولا يخسر حربًا يخطط لها.",
     "Founder of SCRAP. Calm, razor-sharp, and never loses a war he plans."),
    ("rust", "RUST", "قائد الهجوم", "Assault Lead",
     "يقتحم أولًا ويسأل لاحقًا. سمعته تسبقه إلى كل ساحة.",
     "Breaches first, asks later. His reputation walks into every arena before he does."),
    ("glitch", "GLITCH", "خبيرة الأنظمة", "Systems Hacker",
     "تخترق الدفاعات وتطفئ الأضواء قبل أن يدرك العدو ما حدث.",
     "Cracks defenses and kills the lights before the enemy knows what happened."),
    ("nova", "NOVA", "القنّاصة", "Sniper",
     "طلقة واحدة، خصم واحد. لا تحتاج إلى أكثر.",
     "One shot, one down. She never needs more."),
    ("duster", "DUSTER", "سائق الهروب", "Getaway Driver",
     "يعرف كل طريق مختصر في خريطة الخردة، ويصل دائمًا قبل الجميع.",
     "Knows every shortcut on the scrap map and always arrives first."),
    ("cinder", "CINDER", "خبير التفجيرات", "Demolitions Expert",
     "حيث يمرّ، تتحول الجدران إلى ممرات.",
     "Where he walks, walls become doorways."),
]

# slug, name_ar, name_en, icon
CATEGORIES = [
    ("weapons", "الأسلحة", "Weapons", "gun"),
    ("melee", "القتال القريب", "Melee", "blade"),
    ("armor", "الدروع", "Armor", "shield"),
    ("gadgets", "الأدوات", "Gadgets", "chip"),
    ("vehicles", "المركبات", "Vehicles", "wheel"),
    ("skins", "المظاهر", "Skins", "mask"),
]

# slug, category, name_ar, name_en, rarity, price, (power, speed, range, control), featured, art kind,
# desc_ar, desc_en
PRODUCTS = [
    ("static-9-pistol", "weapons", "مسدس ستاتيك-9", "Static-9 Pistol", "uncommon", 1200, (55, 82, 40, 72), 0, "pistol",
     "مسدس خفيف سريع الإطلاق، مثالي للاشتباكات القريبة والتنقل بين المعارك.",
     "A light, rapid-fire sidearm built for close skirmishes and fast repositioning."),
    ("rustfang-rifle", "weapons", "بندقية رست فانغ", "Rustfang Rifle", "rare", 4800, (78, 55, 85, 66), 0, "rifle",
     "بندقية متوسطة المدى مصنوعة من بقايا آليات قديمة، ثابتة ودقيقة.",
     "A mid-range rifle forged from old machine wreckage. Stable and precise."),
    ("scorch-cannon", "weapons", "مدفع سكورتش", "Scorch Cannon", "epic", 9500, (95, 34, 45, 50), 0, "shotgun",
     "مدفع قصير المدى بقوة تدمير هائلة. أطلق مرة واحدة واترك الباقي للحريق.",
     "A short-range cannon with devastating force. Fire once and let the flames do the rest."),
    ("voidline-railgun", "weapons", "مدفع فويدلاين الكهرومغناطيسي", "Voidline Railgun", "legendary", 24000,
     (99, 28, 98, 60), 1, "railgun",
     "سلاح أسطوري يخترق الدروع من مسافات بعيدة. لا يمتلكه إلا قادة SCRAP.",
     "A legendary armor-piercing weapon for extreme distances. Only SCRAP leaders carry one."),
    ("scrapper-cleaver", "melee", "ساطور سكرابر", "Scrapper Cleaver", "common", 650, (60, 66, 10, 76), 0, "cleaver",
     "الساطور الأول لكل عضو جديد: ثقيل، بسيط، وفعّال.",
     "Every new member's first blade: heavy, simple and effective."),
    ("arc-blade", "melee", "نصل القوس", "Arc Blade", "epic", 6200, (86, 90, 15, 72), 1, "blade",
     "نصل مشحون بالطاقة يقطع الدروع كأنها ورق. سريع جدًا ويتطلب مهارة.",
     "An energy-charged blade that cuts through armor like paper. Very fast, and demands skill."),
    ("gravemaker-hammer", "melee", "مطرقة صانع القبور", "Gravemaker Hammer", "rare", 3100, (93, 28, 10, 55), 0, "hammer",
     "ضربة واحدة تكفي لتغيير مجرى المعركة. بطيئة، لكنها لا تُنسى.",
     "One swing can turn the tide of a fight. Slow, but unforgettable."),
    ("junkyard-vest", "armor", "سترة الخردة", "Junkyard Vest", "common", 900, (20, 70, 0, 65), 0, "vest",
     "سترة مرقعة من صفائح معدنية تؤمّن حماية أساسية دون إبطاء الحركة.",
     "A patchwork vest of scrap plates. Basic protection without slowing you down."),
    ("bulwark-shield", "armor", "درع الحصن", "Bulwark Shield", "rare", 2700, (30, 35, 0, 88), 0, "shield",
     "درع ثقيل يحوّلك إلى جدار متحرك في خط المواجهة.",
     "A heavy shield that turns you into a walking wall on the front line."),
    ("reaper-helm", "armor", "خوذة الحاصد", "Reaper Helm", "epic", 7800, (45, 60, 20, 90), 1, "helmet",
     "خوذة بزجاج أحمر تكشف الأهداف وتخفي وجهك. رمز الرعب في الساحة.",
     "A red-visored helm that highlights targets and hides your face. A symbol of fear in the arena."),
    ("ghost-drone", "gadgets", "طائرة الشبح المسيّرة", "Ghost Drone", "rare", 3400, (35, 92, 80, 70), 0, "drone",
     "طائرة استطلاع صامتة ترسل لك مواقع الأعداء قبل أن تدخل المكان.",
     "A silent recon drone that marks enemies before you walk in."),
    ("signal-jammer", "gadgets", "مشوّش الإشارة", "Signal Jammer", "uncommon", 1500, (10, 50, 60, 85), 0, "chip",
     "يقطع اتصالات الخصوم لبضع ثوانٍ حاسمة. الصمت سلاح أيضًا.",
     "Cuts enemy comms for a few crucial seconds. Silence is a weapon too."),
    ("emp-core", "gadgets", "نواة النبضة الكهرومغناطيسية", "EMP Core", "legendary", 12000, (80, 70, 75, 55), 0, "core",
     "نواة نادرة تُسقط كل الأجهزة في محيطها. استخدمها مرة واحدة وغيّر النتيجة.",
     "A rare core that shuts down every device around it. Use it once and rewrite the outcome."),
    ("dust-runner-buggy", "vehicles", "عربة دست رانر", "Dust Runner Buggy", "epic", 8800, (60, 92, 30, 74), 1, "car",
     "عربة صحراوية خفيفة بمحرك مضاعف. تعبر الكثبان كأنها طريق معبّد.",
     "A light desert buggy with a twin engine. Crosses dunes like paved roads."),
    ("rattler-bike", "vehicles", "دراجة الأفعى", "Rattler Bike", "rare", 4200, (40, 96, 20, 68), 0, "bike",
     "دراجة نارية سريعة بصوت محرك يُسمع من بعيد. سرعتها تُربك الأعداء.",
     "A fast motorbike whose engine can be heard from afar. Its speed confuses the enemy."),
    ("crimson-skull-mask", "skins", "قناع الجمجمة القرمزية", "Crimson Skull Mask", "uncommon", 1800, (0, 0, 0, 0), 1, "mask",
     "القناع الرسمي لأعضاء SCRAP. يمنح مظهرك هيبة فورية.",
     "The official SCRAP member mask. Gives your look instant authority."),
    ("black-ash-jacket", "skins", "سترة الرماد الأسود", "Black Ash Jacket", "rare", 2200, (0, 0, 0, 0), 0, "jacket",
     "سترة جلدية سوداء بخطوط حمراء متوهجة. أناقة العصابات في أبهى صورها.",
     "A black leather jacket with glowing red lines. Gang style at its finest."),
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
                (slug, cat_ids[cat], n_ar, n_en, d_ar, d_en, price, rarity, f"{ART_DIR}/item-{slug}.svg",
                 *st, feat, now - i * 3600))
        for i, (slug, t_ar, t_en, s_ar, s_en, b_ar, b_en, pinned, days) in enumerate(NEWS):
            ts = now - days * DAY
            db.execute(
                "INSERT INTO news(title_ar,title_en,summary_ar,summary_en,body_ar,body_en,image,pinned,published,"
                "created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,1,?,?)",
                (t_ar, t_en, s_ar, s_en, b_ar, b_en, f"{ART_DIR}/news-{i + 1}.svg", pinned, ts, ts))
