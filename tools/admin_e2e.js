const { chromium } = require('playwright');
const S = process.argv[2];
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1300, height: 850 } });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if (m.type() === 'error' && !/fonts\.g|ERR_|Failed to load resource/.test(m.text())) errs.push('console ' + m.text()); });
  const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  await p.goto('http://localhost:8000/admin'); await p.waitForSelector('#u');
  // wrong password first
  await p.fill('#u', 'admin'); await p.fill('#p', 'wrong-pass-123'); await p.click('button[type=submit]');
  await p.waitForSelector('.msg-err:not([hidden])'); ok(true, 'wrong password rejected');
  await p.fill('#p', (process.env.PW || 'Scrap-Admin-2026x')); await p.click('button[type=submit]');
  await p.waitForSelector('.shell'); ok(true, 'login ok');
  await p.screenshot({ path: S + '/admin-dash.png' });
  // news create
  await p.goto('http://localhost:8000/admin#/news'); await p.waitForSelector('table');
  await p.click('.toolbar .btn-primary');
  await p.waitForSelector('.modal');
  await p.fill('input[name=title_ar]', 'خبر تجريبي'); await p.fill('input[name=title_en]', 'Test news');
  await p.fill('textarea[name=body_ar]', 'نص الخبر'); await p.fill('textarea[name=body_en]', 'News body');
  // upload image via picker
  await p.click('.imgpick .btn'); await p.waitForSelector('.modal.wide >> nth=1').catch(()=>{});
  const input = await p.$('.overlay:last-of-type input[type=file]');
  await input.setInputFiles(S + '/test.png'); await p.waitForTimeout(800);
  await p.click('.modal footer .btn-primary'); await p.waitForTimeout(800);
  ok(await p.locator('td', { hasText: 'خبر تجريبي' }).count() > 0, 'news created (AR title in list)');
  const pub = await (await p.request.get('http://localhost:8000/api/news?limit=50')).json();
  const mine = pub.items.find(i => i.title_en === 'Test news');
  ok(!!mine && /^\/uploads\/.+\.png$/.test(mine.image), 'news public + uploaded image attached: ' + (mine && mine.image));
  const up = await p.request.get('http://localhost:8000' + mine.image); ok(up.status() === 200 && up.headers()['content-type'] === 'image/png', 'uploaded image served');
  // edit
  await p.locator('tr', { hasText: 'خبر تجريبي' }).locator('.btn-sm').first().click(); await p.waitForSelector('.modal');
  await p.fill('input[name=title_en]', 'Test news EDITED'); await p.click('.modal footer .btn-primary'); await p.waitForTimeout(700);
  const pub2 = await (await p.request.get('http://localhost:8000/api/news?limit=50')).json();
  ok(pub2.items.some(i => i.title_en === 'Test news EDITED'), 'news edited');
  // product create
  await p.goto('http://localhost:8000/admin#/products'); await p.waitForSelector('table');
  await p.click('.toolbar .btn-primary'); await p.waitForSelector('.modal');
  await p.fill('input[name=name_ar]', 'سلاح اختبار'); await p.fill('input[name=name_en]', 'Test Weapon'); await p.fill('input[name=price]', '777');
  await p.selectOption('select[name=rarity]', 'legendary'); await p.fill('input[name=stat_power]', '91');
  await p.click('.modal footer .btn-primary'); await p.waitForTimeout(800);
  const pr = await (await p.request.get('http://localhost:8000/api/products/test-weapon')).json();
  ok(pr.item && pr.item.price === 777 && pr.item.rarity === 'legendary' && pr.item.stat_power === 91, 'product created with slug test-weapon');
  await p.screenshot({ path: S + '/admin-products.png' });
  // delete product + news
  for (const [hash, txt] of [['products', 'Test Weapon'], ['news', 'Test news EDITED']]) {
    await p.goto('http://localhost:8000/admin#/' + hash); await p.waitForSelector('table');
    await p.locator('tr', { hasText: hash === 'news' ? 'Test news' : 'سلاح اختبار' }).locator('.btn-danger').click();
    await p.click('.modal footer .btn-danger'); await p.waitForTimeout(600);
  }
  const gone = await p.request.get('http://localhost:8000/api/products/test-weapon'); ok(gone.status() === 404, 'product deleted');
  // settings save
  await p.goto('http://localhost:8000/admin#/settings'); await p.waitForSelector('.savebar');
  await p.locator('.setting-block input.input[lang=ar]').first().fill('GANG KICKER AR'); await p.click('.savebar .btn-primary'); await p.waitForTimeout(800);
  const boot = await (await p.request.get('http://localhost:8000/api/boot')).json(); ok(boot.settings.hero_kicker.ar === 'GANG KICKER AR', 'settings saved & public');
  await p.screenshot({ path: S + '/admin-settings.png' });
  // applications: submit public form then see it
  const jr = await p.request.post('http://localhost:8000/api/join', { data: { gamertag: 'Tester', discord: 'x#1', message: 'hi', lang: 'en' }, headers: { Origin: 'http://localhost:8000' } });
  ok(jr.status() === 200, 'public join form accepted');
  await p.goto('http://localhost:8000/admin#/applications'); await p.waitForSelector('table'); ok(await p.locator('td', { hasText: 'Tester' }).count() > 0, 'application visible in admin');
  await p.locator('tr', { hasText: 'Tester' }).locator('.btn-sm').first().click(); await p.waitForSelector('.modal');
  await p.selectOption('select[name=status]', 'accepted'); await p.click('.modal footer .btn-primary'); await p.waitForTimeout(600);
  ok(await p.locator('.pill.ok', { hasText: /مقبول|Accepted/ }).count() > 0, 'application status updated');
  // language switch in admin
  await p.click('.lang-mini button:has-text("EN")'); await p.waitForTimeout(500);
  ok(await p.evaluate(() => document.documentElement.dir) === 'ltr', 'admin switches to LTR');
  console.log('ERRORS:', errs.length ? errs.join('\n') : 'none');
  await b.close();
})().catch(e => { console.log('E2E CRASH', e.message); process.exit(1); });
