/* End-to-end browser test of the CMS. Usage: node tools/cms_e2e.js http://127.0.0.1:8130 <admin-password> */
const { chromium } = require('playwright');
const [, , BASE = 'http://127.0.0.1:8130', PW = 'Test-Password-2026'] = process.argv;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1360, height: 900 } });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(String(e))); page.on('console', (m) => { if (m.type() === 'error' && !/fonts|ERR_|Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await page.goto(BASE + '/admin');
  await page.fill('#u', 'admin'); await page.fill('#p', PW); await page.click('button[type=submit]');
  await page.waitForSelector('.shell');
  ok(true, 'login');
  const pages = ['dashboard', 'news', 'pages', 'members', 'products', 'categories', 'orders', 'applications', 'media', 'design', 'settings', 'discord', 'roles', 'users', 'audit', 'backup', 'account'];
  for (const p of pages) {
    await page.goto(`${BASE}/admin#/${p}`); await page.waitForTimeout(350);
    const bad = await page.locator('.msg-err:visible').count();
    ok(bad === 0 && (await page.locator('.main h1').innerText()).length > 0, 'admin page ' + p);
  }
  // dashboard numbers render
  await page.goto(BASE + '/admin#/dashboard'); await page.waitForSelector('.bars');
  ok(await page.locator('.stat').count() >= 10, 'dashboard stat cards');

  // ---- create a page via the UI
  await page.goto(BASE + '/admin#/pages'); await page.waitForSelector('.toolbar .btn-primary');
  await page.click('.toolbar .btn-primary');
  await page.fill('.modal input[name=title_ar]', 'القواعد'); await page.fill('.modal input[name=title_en]', 'House Rules');
  await page.fill('.modal textarea[name=body_en]', '## Rule one\n\nNo cheating.\n\nSecond paragraph.');
  await page.check('.modal input[name=in_menu]');
  await page.click('.modal footer .btn-primary'); await page.waitForTimeout(500);
  ok(await page.locator('td:has-text("/p/house-rules")').count() === 1, 'page created in admin list');

  // ---- design: change colour + hide a home section + autosave -> still NOT live
  await page.goto(BASE + '/admin#/design'); await page.waitForSelector('.prev-frame');
  await page.waitForTimeout(1200);
  const frame = page.frameLocator('.prev-frame');
  await page.locator('input[type=color]').first().evaluate((el) => { el.value = '#00aa55'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await page.waitForTimeout(400);
  const liveAccent = await frame.locator('html').evaluate((el) => getComputedStyle(el).getPropertyValue('--red').trim());
  ok(liveAccent === '#00aa55', 'visual editor updates preview instantly (' + liveAccent + ')');
  // hide the "news" home section: uncheck its box in the sections list
  const row = page.locator('.orderlist').first().locator('li', { hasText: /News|الأخبار/ });
  await row.locator('input[type=checkbox]').uncheck();
  await page.waitForTimeout(1200);
  ok((await page.locator('.autosave').innerText()).includes('✓'), 'autosave shows saved');
  ok((await page.locator('.pubbar .pill.warn').count()) === 1, 'pending-changes badge shown');
  const pub = await ctx.newPage(); await pub.goto(BASE + '/?lang=en'); await pub.waitForSelector('.hero');
  const accentBefore = await pub.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--red').trim());
  ok(accentBefore !== '#00aa55', 'draft NOT live before publish');
  ok(await pub.locator('text=Latest News').count() === 1, 'news section still on live site before publish');
  // preview tab shows draft
  const prev = await ctx.newPage(); await prev.goto(BASE + '/?preview=1&lang=en'); await prev.waitForSelector('.hero'); await prev.waitForTimeout(600);
  ok(await prev.locator('text=Latest News').count() === 0, 'preview tab shows draft (news hidden)');
  ok(await prev.locator('.preview-ribbon').count() === 1, 'preview ribbon visible');
  // publish
  await page.click('.pubbar .btn-primary'); await page.click('.modal footer .btn-primary'); await page.waitForTimeout(800);
  ok(await page.locator('.pubbar .pill.ok').count() === 1, 'publish clears pending');
  await pub.reload(); await pub.waitForSelector('.hero'); await pub.waitForTimeout(500);
  ok(await pub.locator('text=Latest News').count() === 0, 'news section hidden on live site after publish');
  ok((await pub.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--red').trim())) === '#00aa55', 'accent colour live after publish');
  // menu shows the custom page
  ok(await pub.locator('#nav a[href="/p/house-rules"]').count() === 1, 'custom page in site menu');
  await pub.goto(BASE + '/p/house-rules?lang=en'); await pub.waitForSelector('.prose');
  ok(await pub.locator('.prose h2:has-text("Rule one")').count() === 1 && /House Rules/.test(await pub.title()), 'custom page renders');

  // ---- undo the publish from the log
  await page.goto(BASE + '/admin#/audit'); await page.waitForTimeout(600); await page.waitForSelector('tbody tr');
  const undo = page.locator('tbody tr', { hasText: 'settings' }).locator('.btn').first();
  await undo.click(); await page.click('.modal footer .btn-primary'); await page.waitForTimeout(700);
  await pub.goto(BASE + '/?lang=en'); await pub.waitForSelector('.hero');
  ok(await pub.locator('text=Latest News').count() === 1, 'undo of publish restores the live site');

  // ---- order through the public UI, then handle it in admin
  await pub.goto(BASE + '/shop?lang=en'); await pub.waitForSelector('.product-card');
  await pub.locator('.product-card a.card-title, .product-card .card-title a').first().click(); await pub.waitForSelector('.product-page');
  await pub.click('.order-block .btn-primary'); await pub.fill('#o-buyer', 'E2E Buyer'); await pub.fill('#o-dc', 'e2e#1'); await pub.fill('#o-qty', '3');
  await pub.click('.order-panel button[type=submit]'); await pub.waitForSelector('.panel.success');
  ok(true, 'order submitted from product page');
  await page.goto(BASE + '/admin#/orders'); await page.waitForTimeout(600); await page.waitForSelector('tbody tr');
  ok(await page.locator('td:has-text("E2E Buyer")').count() === 1, 'order visible in admin');
  await page.locator('tbody tr', { hasText: 'E2E Buyer' }).locator('.btn:not(.btn-danger)').first().click();
  await page.selectOption('.modal select[name=status]', 'done'); await page.fill('.modal input[name=ticket_url]', 'https://discord.com/channels/1/2');
  await page.click('.modal footer .btn-primary'); await page.waitForTimeout(500);
  ok(await page.locator('tr:has-text("E2E Buyer") .pill.ok').count() === 1, 'order marked done');

  // ---- roles & mobile layout
  await page.goto(BASE + '/admin#/roles'); await page.waitForTimeout(600); await page.waitForSelector('tbody tr');
  ok(await page.locator('tbody tr').count() >= 3, 'default ranks listed');
  await page.setViewportSize({ width: 390, height: 800 });
  for (const p of ['dashboard', 'design', 'orders']) {
    await page.goto(`${BASE}/admin#/${p}`); await page.waitForTimeout(400);
    ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 2), 'no horizontal overflow on phone: ' + p);
  }
  await pub.setViewportSize({ width: 390, height: 800 }); await pub.goto(BASE + '/?lang=ar'); await pub.waitForSelector('.hero');
  ok(await pub.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 2), 'site has no horizontal overflow on phone');
  ok(errs.length === 0, 'no JS errors ' + errs.join(' | '));
  await browser.close();
  console.log(fails ? `\n${fails} FAILED` : '\nALL PASSED'); process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
