// usage: node tools/shoot.js <outdir>  — screenshots key pages in both languages/viewports and reports JS errors
const { chromium } = require('playwright');
const out = process.argv[2];
(async () => {
  const b = await chromium.launch();
  const errs = [];
  const jobs = [
    ['home-ar-desktop', '/', {width:1366,height:800}, 'ar'],
    ['home-en-desktop', '/?lang=en', {width:1366,height:800}, 'en'],
    ['shop-ar-mobile', '/shop', {width:390,height:844}, 'ar'],
    ['product-en-desktop', '/shop/arc-blade?lang=en', {width:1366,height:800}, 'en'],
  ];
  for (const [name, url, vp, lang] of jobs) {
    const ctx = await b.newContext({ viewport: vp, deviceScaleFactor: 1 });
    const p = await ctx.newPage();
    p.on('pageerror', e => errs.push(name + ' PAGEERROR ' + e.message));
    p.on('console', m => { if (m.type() === 'error' && !/fonts\.g|ERR_|Failed to load resource/.test(m.text())) errs.push(name + ' console ' + m.text()); });
    await p.goto('http://localhost:8000' + url, { waitUntil: 'load' });
    await p.waitForTimeout(1800);
    await p.screenshot({ path: `${out}/${name}.png` });
    if (name === 'home-ar-desktop') {
      await p.evaluate(() => window.scrollTo(0, 1500)); await p.waitForTimeout(900);
      await p.screenshot({ path: `${out}/home-ar-scrolled.png` });
    }
    const info = await p.evaluate(() => ({ lang: document.documentElement.lang, dir: document.documentElement.dir, h1: (document.querySelector('h1')||{}).textContent, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
    console.log(name, JSON.stringify(info));
    await ctx.close();
  }
  console.log('ERRORS:', errs.length ? errs.join('\n') : 'none');
  await b.close();
})();
