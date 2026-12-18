const { chromium } = require('playwright');
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
const AR = /[\u0600-\u06FF]/;
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8000/shop/arc-blade'); await p.waitForSelector('h1');
  ok(await p.evaluate(() => document.documentElement.lang + '/' + document.documentElement.dir) === 'ar/rtl', 'default = Arabic / RTL');
  await p.evaluate(() => { window.__marker = 42; });
  const h1ar = await p.textContent('h1');
  await p.click('.lang-btn[data-lang=en]'); await p.waitForFunction(() => document.documentElement.lang === 'en');
  ok(await p.evaluate(() => window.__marker) === 42, 'language switched WITHOUT page reload');
  ok(await p.evaluate(() => document.documentElement.dir) === 'ltr', 'EN => LTR');
  const h1en = await p.textContent('h1'); ok(h1en === 'Arc Blade' && h1en !== h1ar, `product title translated: "${h1ar}" -> "${h1en}"`);
  ok(await p.evaluate(() => localStorage.getItem('scrap_lang')) === 'en' && (await ctx.cookies()).some(c => c.name === 'scrap_lang' && c.value === 'en'), 'choice saved in localStorage + cookie');
  ok((await p.title()).startsWith('Arc Blade'), 'document title translated: ' + await p.title());
  // persistence: new page in same context (returning visitor), no ?lang
  const p2 = await ctx.newPage(); await p2.goto('http://localhost:8000/news'); await p2.waitForSelector('h1');
  ok(await p2.evaluate(() => document.documentElement.lang + '/' + document.documentElement.dir) === 'en/ltr', 'returning visitor keeps English');
  const html = await (await ctx.request.get('http://localhost:8000/news')).text();
  ok(/<html lang="en" dir="ltr">/.test(html), 'server renders saved language (cookie) on first byte');
  await p2.close();
  // completeness: EN must contain zero Arabic characters on every page; also while navigating via SPA
  const routes = ['/', '/news', '/news/1', '/gang', '/shop', '/shop/voidline-railgun', '/join', '/missing-page'];
  for (const r of routes) {
    await p.goto('http://localhost:8000' + r); await p.waitForSelector('h1'); await p.waitForTimeout(500);
    const txt = await p.evaluate(() => document.body.innerText + ' ' + [...document.querySelectorAll('[aria-label],[placeholder],img[alt]')].map(e => e.getAttribute('aria-label') + ' ' + e.getAttribute('placeholder') + ' ' + e.getAttribute('alt')).join(' '));
    const m = txt.match(/[\u0600-\u06FF]+/g);
    ok(!m, `EN ${r}: no Arabic leaks` + (m ? ' -> ' + m.slice(0, 5).join(',') : ''));
  }
  // Arabic: list remaining Latin words (should only be brand/proper names)
  await p.click('.lang-btn[data-lang=ar]'); await p.waitForFunction(() => document.documentElement.lang === 'ar');
  for (const r of routes) {
    await p.goto('http://localhost:8000' + r); await p.waitForSelector('h1'); await p.waitForTimeout(500);
    const txt = await p.evaluate(() => document.body.innerText);
    const lat = [...new Set((txt.match(/[A-Za-z][A-Za-z'-]+/g) || []))];
    console.log(`INFO AR ${r}: latin words = ${lat.join(' ') || '-'}`);
  }
  // join form works in both languages & validation message is localised
  await p.goto('http://localhost:8000/join'); await p.waitForSelector('form'); await p.click('form button[type=submit]');
  ok((await p.textContent('.form-error')).includes('مطلوب'), 'join validation error in Arabic');
  await p.click('.lang-btn[data-lang=en]'); await p.waitForTimeout(400);
  await p.click('form button[type=submit]'); ok((await p.textContent('.form-error')).includes('required'), 'join validation error in English');
  // SPA nav + transitions + back button
  await p.goto('http://localhost:8000/'); await p.waitForSelector('h1'); await p.evaluate(() => { window.__m = 1; });
  await p.click('nav a[data-nav="/shop"]'); await p.waitForSelector('.product-card'); await p.click('.product-card a.card-title, .product-card .card-title a');
  await p.waitForSelector('.product-page'); await p.goBack(); await p.waitForSelector('.product-card');
  ok(await p.evaluate(() => window.__m) === 1 && p.url().endsWith('/shop'), 'SPA navigation + back button without reload');
  // mobile menu
  await p.setViewportSize({ width: 390, height: 800 }); await p.click('#menu-btn'); ok(await p.isVisible('#nav a[data-nav="/news"]'), 'mobile menu opens');
  console.log('JS ERRORS:', errs.length ? errs.join(' | ') : 'none');
  await b.close();
})().catch(e => { console.log('CRASH', e.message); process.exit(1); });
