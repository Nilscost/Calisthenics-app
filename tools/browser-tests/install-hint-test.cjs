// 9.6: the "Add to Home Screen first" hint of the web build (web/.../install-hint.js).
// Serves the production web build and checks: iPhone browser -> hint shown, "Continue in the browser" hides it and it
// stays hidden after a reload; Android browser -> hint shown; desktop browser and installed (standalone) app -> no hint.
// Env: WEB_DIST (default web/build/dist/wasmJs/productionExecutable).
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const dist = path.resolve(process.env.WEB_DIST || 'web/build/dist/wasmJs/productionExecutable');
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
const ANDROID = 'Mozilla/5.0 (Linux; Android 15; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36';
const TYPES = { '.html': 'text/html', '.js': 'application/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.webmanifest': 'application/manifest+json' };

function serve() {
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html';
    const file = path.join(dist, rel);
    if (!file.startsWith(dist) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise(r => server.listen(0, '127.0.0.1', () => r(server)));
}

const visible = page => page.evaluate(() => !!document.getElementById('install-hint'));

(async () => {
  if (!fs.existsSync(path.join(dist, 'install-hint.js'))) throw new Error(`install-hint.js missing in ${dist}`);
  const server = await serve();
  const base = `http://127.0.0.1:${server.address().port}/`;
  const fail = m => { throw new Error(m); };
  try {
    const wk = await webkit.launch({ headless: true });
    let ctx = await wk.newContext({ userAgent: IPHONE, viewport: { width: 390, height: 844 }, hasTouch: true });
    let page = await ctx.newPage();
    await page.goto(base); await page.waitForSelector('#install-hint', { timeout: 30000 });
    const text = await page.textContent('#install-hint');
    if (!/Add to Home Screen/.test(text) || !/questionnaire/.test(text)) fail(`iPhone hint text: ${text}`);
    await page.click('#install-hint-continue');
    if (await visible(page)) fail('hint still shown after Continue');
    await page.reload(); await page.waitForTimeout(1500);
    if (await visible(page)) fail('hint came back after Continue + reload');
    await ctx.close();
    ctx = await wk.newContext({ viewport: { width: 1280, height: 800 } });
    page = await ctx.newPage(); await page.goto(base); await page.waitForTimeout(1500);
    if (await visible(page)) fail('hint shown on a desktop browser');
    await ctx.close(); await wk.close();

    const cr = await chromium.launch({ headless: true });
    ctx = await cr.newContext({ userAgent: ANDROID, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    page = await ctx.newPage(); await page.goto(base); await page.waitForSelector('#install-hint', { timeout: 30000 });
    await ctx.close();
    ctx = await cr.newContext({ userAgent: ANDROID, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    page = await ctx.newPage();
    await page.addInitScript(() => { const m = window.matchMedia.bind(window); window.matchMedia = q => q.includes('display-mode: standalone') ? { matches: true, media: q, addEventListener() {}, removeEventListener() {} } : m(q); });
    await page.goto(base); await page.waitForTimeout(1500);
    if (await visible(page)) fail('hint shown in the installed (standalone) app');
    await ctx.close(); await cr.close();
    console.log('install hint: iPhone shown + dismiss persists, Android shown, desktop and standalone hidden: OK');
  } finally { server.close(); }
})().catch(e => { console.error(e); process.exit(1); });
