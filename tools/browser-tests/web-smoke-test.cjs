// Browser smoke test of the production web build (Phase 3c).
//
// Serves web/build/dist/wasmJs/productionExecutable on a random local port, opens it at iPhone size (390x844) in
// WebKit and Chromium with a fresh context each, and walks: onboarding -> Train -> Round preview -> reload (state kept).
// Compose for web draws everything on one canvas and exposes no DOM/accessibility tree (checked: the body holds only
// empty divs), so the walk clicks fixed CSS-pixel positions of this fixed viewport and verifies each step from
// screenshot pixels (ultramarine buttons, grey disabled button, background colour, screen changed and settled).
//
// Phase 4a: the walk then starts a real workout (shared SessionRunner in the page): session screen, running timer, Web Audio
// start cue, Done, End workout (confirm), end screen, Done, History shows it, survives a reload; and a mid-workout reload
// offers recovery (Continue -> session -> end -> History shows a second workout).
//
// Phase 4b: the walk also checks the demo clip in the session screen (a muted, looping, playing <video> over the canvas),
// a real thumbnail on the Progress tree, browser Back / Escape from Preview to Train (history.back()), and a backup round
// trip: change a setting, Export (download), wipe all browser storage, redo onboarding, Check + Restore the downloaded file,
// and see History and the setting come back.
//
// Phase 5: at the end the context goes offline and the page is reloaded: the service worker must serve the app and History
// must still show the saved workouts. With WEB_SMOKE_URL the run targets a deployed site (e.g. GitHub Pages) instead of the
// local dist folder.
//
// Env: WEB_SMOKE_URL (deployed base URL; skips the local server), WEB_DIST (default web/build/dist/wasmJs/productionExecutable), WEB_SMOKE_OUT (screenshot dir, default
// $TMPDIR/web-smoke), WEB_SMOKE_ENGINES (comma list, default "webkit,chromium").
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { PNG } = require('pngjs');
const http = require('node:http');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const dist = process.env.WEB_DIST || path.join(__dirname, '../../web/build/dist/wasmJs/productionExecutable');
const outDir = process.env.WEB_SMOKE_OUT || path.join(os.tmpdir(), 'web-smoke');
const engines = (process.env.WEB_SMOKE_ENGINES || 'webkit,chromium').split(',');

// Console policy (every console/page error fails except the exact allow-list): see console-policy.cjs
const { ALLOWED_CONSOLE_ERRORS } = require('./console-policy.cjs');

const BLUE = [48, 58, 242];   // ultramarine accent #303AF2
const PAPER = [247, 245, 240]; // background #F7F5F0
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json',
  '.md': 'text/markdown', '.ttf': 'font/ttf', '.xml': 'application/xml', '.map': 'application/json', '.txt': 'text/plain',
  '.mp4': 'video/mp4', '.webp': 'image/webp' };

function serve() {
  const server = http.createServer((req, res) => {
    if (server.down) { req.socket.destroy(); return; }
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let file = path.join(dist, rel.endsWith('/') ? rel + 'index.html' : rel);
    if (!file.startsWith(dist) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end('not found'); return; }
    const size = fs.statSync(file).size;
    const headers = { 'content-type': MIME[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store', 'accept-ranges': 'bytes' };
    // WebKit only plays video from a server that answers byte-range requests (as GitHub Pages does)
    const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
    if (m && (m[1] || m[2])) {
      const start = m[1] ? Number(m[1]) : Math.max(0, size - Number(m[2]));
      const end = m[1] && m[2] ? Math.min(Number(m[2]), size - 1) : size - 1;
      if (start >= size || start > end) { res.writeHead(416, { 'content-range': `bytes */${size}` }); res.end(); return; }
      res.writeHead(206, { ...headers, 'content-range': `bytes ${start}-${end}/${size}`, 'content-length': end - start + 1 });
      fs.createReadStream(file, { start, end }).pipe(res);
      return;
    }
    res.writeHead(200, { ...headers, 'content-length': size });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise(resolve => server.listen(0, '127.0.0.1', () => resolve(server)));
}

const sleep = ms => new Promise(r => setTimeout(r, ms));
const near = (px, rgb, tol = 40) => px.every((v, i) => Math.abs(v - rgb[i]) <= tol);

async function run(engine, browserType, base, server, notes) {
  const dir = path.join(outDir, engine);
  fs.mkdirSync(dir, { recursive: true });
  const browser = await browserType.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, hasTouch: true, acceptDownloads: true });
  const page = await context.newPage();
  const errors = [], allowed = [];
  page.on('console', m => {
    if (m.type() !== 'error') return;
    const text = m.text(), url = m.location().url || '';
    const hit = ALLOWED_CONSOLE_ERRORS.find(a => a.engines.includes(engine) && a.text(text) && a.source(url));
    (hit ? allowed : errors).push(hit ? { id: hit.id } : `${text} (${url})`);
  });
  page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  let shotName = 'start';   // the last screenshot taken, so a failure can be placed in the walk
  // A failed request is an error, with one exception: a demo clip request that the browser cancelled because the app
  // released that clip (DemoClips.wasmJs.kt: removeAttribute('src') + load(), when a block ends or the screen changes) or
  // because the test reloaded the page, after the request had started. Linux WebKit still has the clip's request open at
  // that moment and reports it as "Load request cancelled". The clip itself must have played (checked in the walk).
  const CANCELLED = /^(Load request cancelled|net::ERR_ABORTED)$/;
  const clipReleases = [], reloads = [], failedRequests = [], benignAborts = [];
  await page.exposeBinding('__calClipReleased', (_, url, t) => { clipReleases.push({ url, t }); });
  await page.addInitScript(() => {
    const load = HTMLMediaElement.prototype.load;
    HTMLMediaElement.prototype.load = function () {
      if (this.dataset && this.dataset.calClip && !this.hasAttribute('src')) window.__calClipReleased(new URL(this.dataset.calClip, document.baseURI).href, Date.now());
      return load.call(this);
    };
  });
  // Playwright's Linux WebKit shows a WebGL canvas one frame late: what the app draws in frame N reaches the screen only
  // when frame N+1 is drawn. Compose draws only on change, so its last frame before going idle (the end screen's cards,
  // a label that just loaded, the end of a dialog fade) never appears and every pixel check after it times out.
  // preserveDrawingBuffer makes WebKit show each frame as it is drawn; the test reads the screen, the app is unchanged.
  // (Checked by drawing on the app's own context: red, then green in the next frame -> the screen showed red only then.)
  if (engine === 'webkit') await page.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, attrs, ...rest) {
      if (/^webgl/.test(type)) attrs = { ...attrs, preserveDrawingBuffer: true };
      return getContext.call(this, type, attrs, ...rest);
    };
  });
  const reload = async () => { reloads.push(Date.now()); await page.reload(); };
  page.on('requestfailed', r => failedRequests.push({ r, errorText: (r.failure() && r.failure().errorText) || '', after: shotName, seen: Date.now() }));
  const classifyFailedRequests = () => {
    for (const { r, errorText, after, seen } of failedRequests.splice(0)) {
      const desc = `${r.url()} (${r.resourceType()}, ${errorText}, after ${after})`;
      const started = r.timing().startTime > 0 ? r.timing().startTime : seen;
      const isClip = /\/data\/demos\/[^/]+\.mp4$/.test(new URL(r.url()).pathname);
      const why = !isClip || !CANCELLED.test(errorText) ? null
        : clipReleases.some(c => c.url === r.url() && c.t >= started - 5) ? 'clip released'
        : reloads.some(t => t >= started - 5) ? 'page reloaded' : null;
      if (why) benignAborts.push(`${desc}: ${why}`); else errors.push(`request failed: ${desc}`);
    }
  };
  page.on('response', r => { if (r.status() >= 400) errors.push(`HTTP ${r.status()}: ${r.url()}`); });

  let step = 0;
  const shot = async name => {
    shotName = name;
    const buf = await page.screenshot({ path: path.join(dir, `${String(++step).padStart(2, '0')}-${name}.png`) });
    return buf;
  };
  const pixels = async () => PNG.sync.read(await page.screenshot());
  const px = (img, x, y) => { const i = (img.width * y + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; };
  const same = (a, b) => a.data.equals(b.data);
  const settle = async before => {
    // wait until the screen differs from `before` (when given), then until two shots 250 ms apart are identical
    const deadline = Date.now() + 15000;
    let prev = await pixels();
    for (;;) {
      await sleep(250);
      const cur = await pixels();
      if ((!before || !same(cur, before)) && same(cur, prev)) return cur;
      prev = cur;
      if (Date.now() > deadline) throw new Error(`${engine}: screen did not change/settle`);
    }
  };
  const click = async (x, y) => { const before = await pixels(); await page.mouse.click(x, y); return settle(before); };
  const expect = (cond, what) => { if (!cond) throw new Error(`${engine}: ${what}`); };
  const dbg = (img, x, y) => `pixel(${x},${y})=${px(img, x, y)}`;

  try {
    await page.goto(base);
    await page.waitForSelector('canvas', { timeout: 60000 });
    let img = await settle(null);
    // a blank/background-only first frame would settle too; wait for the Next button to appear
    const appear = Date.now() + 30000;
    while (!near(px(img, 305, 800), BLUE)) {
      expect(Date.now() < appear, 'onboarding Next button did not appear');
      await sleep(300); img = await pixels();
    }
    expect(near(px(img, 5, 400), PAPER, 3), 'background is not #F7F5F0');
    await shot('onboarding-welcome');

    img = await click(334, 800); await shot('onboarding-goal');           // Welcome -> Goal
    img = await click(334, 800); await shot('onboarding-equipment');      // Goal -> Equipment
    img = await click(334, 800); await shot('onboarding-level-1');        // Equipment -> Level (first movement pattern)
    const patterns = 6;
    for (let i = 1; i <= patterns; i++) {
      expect(!near(px(img, 305, 800), BLUE), `level step ${i}: Next should be disabled before choosing`);
      img = await click(285, 182);                                        // "I don't know"
      expect(near(px(img, 210, 182), BLUE), `level step ${i}: "I don't know" not selected (${dbg(img, 210, 182)})`);
      img = await click(190, 420);                                        // "Normal" suggestion
      expect(near(px(img, 305, 800), BLUE), `level step ${i}: Next not enabled after choosing`);
      if (i === 1) await shot('onboarding-level-suggestions');
      img = await click(334, 800);                                        // Next
    }
    await shot('onboarding-training-mode');
    img = await click(334, 800);                                          // Next -> "You are ready"
    await shot('onboarding-ready');
    img = await click(307, 800);                                          // Start training -> Train
    await sleep(500); img = await settle(null);
    expect(near(px(img, 40, 725), BLUE), 'Train: Start workout button missing');
    await shot('train');

    await reload();
    await page.waitForSelector('canvas', { timeout: 60000 });
    const back = Date.now() + 30000;
    for (;;) {
      img = await pixels();
      // after the reload the Train screen is shown directly (onboarding is remembered); onboarding would show Next, not this
      if (near(px(img, 40, 725), BLUE)) break;
      expect(Date.now() < back, 'after reload the Train screen did not appear (onboarding not persisted?)');
      await sleep(300);
    }
    img = await settle(null);
    await shot('train-after-reload');

    // ---- Phase 4a: a real workout in the page --------------------------------------------------------------------------
    const WHITE = [255, 255, 255];
    const waitPx = async (pred, what, ms = 20000) => {
      const end = Date.now() + ms;
      for (;;) {
        const im = await pixels();
        if (pred(im)) return im;
        expect(Date.now() < end, `timeout waiting for ${what}`);
        await sleep(250);
      }
    };
    const tap = async (x, y) => { await page.mouse.click(x, y); await sleep(350); };
    const goTab = async x => { await tap(x, 806); await sleep(1200); return pixels(); };  // 40 Train, 243 History
    const audio = () => page.evaluate(() => { const a = globalThis.__calAudio; return a && { state: a.ctx && a.ctx.state, beeps: a.beeps, spoken: a.spoken.length }; });
    const sessionShowing = im => near(px(im, 150, 803), BLUE, 30) && !near(px(im, 40, 725), BLUE, 10); // DONE button, no Train button
    const endDoneY = im => { for (let y = 380; y < 640; y += 2) if (near(px(im, 80, y), BLUE, 30) && near(px(im, 300, y), BLUE, 30)) return y; return null; };
    // Done on the end screen; a tap that lands while the cards recompose (history comparison arriving) can be lost on WebKit, so retry once
    const tapEndDone = async im => {
      await tap(195, endDoneY(im) + 8); await sleep(1200);
      const again = await pixels();
      if (endDoneY(again) !== null && near(px(again, 200, 650), PAPER, 6)) { await tap(195, endDoneY(again) + 8); await sleep(1200); }
    };
    const endWorkout = async () => {
      await tap(350, 32); await shot('session-menu');                      // overflow menu -> End workout
      await tap(315, 88); await sleep(500); await shot('end-confirm');     // confirm dialog
      await tap(301, 464);                                                 // 9.7 "Save this workout?": Save (Keep training and Discard sit beside it)
      // the end screen's Done button sits under the exercise cards, so its height depends on them (9.3: rating chips on every card): find it
      const im = await waitPx(i => endDoneY(i) !== null && near(px(i, 200, 650), PAPER, 6), 'end screen');
      await sleep(1500);                                                   // "Saved to your history."
      // the cards can change height once the history comparison arrives: read Done's position again after it settled
      return waitPx(i => endDoneY(i) !== null, 'end screen settled');
    };
    // 9.7: workouts under 5 minutes bring up a "Clean up short workouts" card on top of History; answer "Not now" when it shows
    const cleanupCard = im => { let n = 0; for (let y = 162; y < 182; y++) for (let x = 142; x < 198; x++) if (near(px(im, x, y), BLUE, 60)) n++; return n > 40; };
    const openHistory = async () => {
      await goTab(243); const im = await settle(null);
      if (!cleanupCard(im)) return im;
      await shot('history-cleanup-card');
      const after = await click(170, 172);
      expect(!cleanupCard(after), 'History: "Not now" did not close the clean-up card');
      return after;
    };

    // ---- Phase 4b: thumbnails (Progress tree), browser Back and Escape -------------------------------------------------
    const nonWhite = (im, x0, y0, x1, y1) => { let n = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (!near(px(im, x, y), WHITE, 30)) n++; return n; };
    await goTab(140);                                                      // Progress: first tree card shows a picture, not a letter
    img = await waitPx(i => nonWhite(i, 46, 345, 112, 388) > 300, 'a real thumbnail on the first Progress card (not the letter fallback)', 15000);
    await shot('progress-thumbnails');
    await goTab(40);

    // History is empty before the first workout (no card under the week strip)
    await goTab(243);
    img = await settle(null); await shot('history-empty');
    expect(!near(px(img, 300, 420), WHITE, 3), 'History should be empty before the first workout');
    await goTab(40);
    img = await click(313, 725);                                          // Workout preview
    expect(near(px(img, 175, 800), BLUE), 'Preview: Start workout button missing');
    await shot('preview');
    // 9.7: format and rounds sit in a collapsed Settings row above the first exercise; open it, check the choice, close it
    const blueIn = (im, x0, y0, x1, y1) => { let n = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (near(px(im, x, y), BLUE)) n++; return n; };
    const collapsed = img;
    img = await click(195, 115); await shot('preview-settings');
    expect(blueIn(img, 16, 135, 374, 260) > 1500, 'Preview: no selected format segment after opening Settings');
    await page.mouse.click(195, 115); await page.mouse.move(5, 5); await sleep(600);
    img = await settle(null);
    // compare the Notes row and exercises below the Settings toggle (ignoring hover shade on Settings itself)
    const below = im => im.data.subarray(im.width * 150 * 4, im.width * 760 * 4);
    expect(below(img).equals(below(collapsed)), 'Preview: Settings did not collapse again');
    // 9.8 T1: tapping the first exercise's 4:3 picture plays an inline muted <video> inside the card; tapping again closes it
    await page.mouse.click(105, 295); await sleep(1500);
    const previewClips = await page.evaluate(() => [...document.querySelectorAll('video[data-cal-clip]')].map(v => ({ src: v.dataset.calClip, muted: v.muted, loop: v.loop })));
    expect(previewClips.length === 1 && previewClips[0].muted && previewClips[0].loop, `Preview inline clip did not open: ${JSON.stringify(previewClips)}`);
    await shot('preview-inline-clip');
    await page.mouse.click(105, 295); await sleep(600);
    expect(await page.evaluate(() => document.querySelectorAll('video[data-cal-clip]').length === 0), 'Preview inline clip did not close on second tap');
    // browser Back (history.back(), what the iOS/Android swipe does) and Escape go back inside the app, not out of it
    const trainShowing = i => near(px(i, 40, 725), BLUE);
    const historyLen = () => page.evaluate(() => history.length);
    const len0 = await historyLen();
    await page.evaluate(() => history.back());
    await waitPx(trainShowing, 'Train after history.back() from Preview'); await shot('train-after-browser-back');
    expect(page.url().startsWith(base), 'history.back() left the app');
    await click(313, 725);                                                 // Preview again
    await page.keyboard.press('Escape');
    await waitPx(trainShowing, 'Train after Escape on Preview'); await shot('train-after-escape');
    for (let k = 0; k < 3; k++) { await click(313, 725); await sleep(500); await page.evaluate(() => history.back()); await waitPx(trainShowing, 'Train after repeated Back'); }
    await sleep(400);
    expect(await historyLen() <= len0 + 1, `history grew: ${len0} -> ${await historyLen()}`);
    img = await click(313, 725);                                           // Preview for the workout
    // Start workout (from the preview opened above) -> session screen, timer running, cue audio unlocked and played
    await tap(175, 800);
    img = await waitPx(sessionShowing, 'session screen after Start workout');
    await sleep(1000); await shot('session-work');
    const t1 = await pixels(); await sleep(2200); const t2 = await pixels();
    expect(!same(t1, t2), 'session timer did not advance');
    // the demo clip: a muted, looping, autoplaying <video> over the canvas, actually playing (time advances)
    const clipInfo = () => page.evaluate(() => {
      const v = document.querySelector('video[data-cal-clip]');
      if (!v) return null;
      const r = v.getBoundingClientRect();
      return { t: v.currentTime, ready: v.readyState, paused: v.paused, muted: v.muted, loop: v.loop, inline: v.playsInline, w: v.videoWidth,
        rect: [r.left, r.top, r.width, r.height], pe: getComputedStyle(v).pointerEvents, src: v.currentSrc.split('/').slice(-2).join('/') };
    });
    let c1 = null;
    const clipDeadline = Date.now() + 20000;
    while (!(c1 && c1.ready >= 2 && !c1.paused)) { c1 = await clipInfo(); expect(Date.now() < clipDeadline, `demo clip not playing: ${JSON.stringify(c1)}`); await sleep(300); }
    // the clips are short loops, so currentTime wraps: sample several times and require movement between samples
    const samples = [c1.t];
    for (let k = 0; k < 6; k++) { await sleep(250); const c = await clipInfo(); samples.push(c.t); }
    const c2 = await clipInfo();
    // Playwright's Linux WebKit (CI) decodes the clip (videoWidth, readyState 4, not paused) but its media clock stays at 0
    // without an audio device, so advancing time is required in Chromium everywhere and in WebKit on macOS only.
    const mustAdvance = engine === 'chromium' || process.platform === 'darwin';
    expect(!mustAdvance || new Set(samples.map(t => t.toFixed(2))).size >= 4, `demo clip time does not advance: ${JSON.stringify(samples)}`);
    expect(c2.muted && c2.loop && c2.inline && c2.pe === 'none', `clip flags: ${JSON.stringify(c2)}`);
    expect(c2.w === 960 && c2.rect[2] > 200 && c2.rect[1] > 100 && c2.rect[1] + c2.rect[3] < 520, `clip overlay position: ${JSON.stringify(c2)}`);
    await shot('session-clip');
    const au = await audio();
    expect(au && au.state === 'running' && au.beeps >= 1, `Web Audio start cue not played: ${JSON.stringify(au)}`);

    // Done on the first block: the screen moves on to the next block (stretch)
    const before = await pixels();
    await tap(194, 803); await sleep(1200);
    const after = await pixels(); await shot('session-after-done');
    const headerChanged = (() => { for (let y = 60; y < 160; y++) for (let x = 10; x < 380; x++) if (px(before, x, y).some((v, i) => Math.abs(v - px(after, x, y)[i]) > 30)) return true; return false; })();
    expect(headerChanged, 'Done did not advance to the next block');

    // End workout (confirm) -> end screen -> Done -> Train -> History shows the workout; it survives a reload
    img = await endWorkout(); await shot('end-screen');
    await tapEndDone(img);
    img = await settle(null);
    expect(near(px(img, 40, 725), BLUE), 'Done on the end screen did not return to Train');
    img = await openHistory(); await shot('history-after-workout');
    expect(near(px(img, 300, 420), WHITE, 3), 'History does not show the finished workout');
    await reload();
    await page.waitForSelector('canvas', { timeout: 60000 });
    await waitPx(i => near(px(i, 40, 725), BLUE), 'Train after reload');
    img = await openHistory(); await shot('history-after-reload');
    expect(near(px(img, 300, 420), WHITE, 3), 'History lost the workout after reload');

    // Mid-workout reload -> recovery offered -> Continue -> session screen; ending it saves a second workout
    await goTab(40);
    await tap(313, 725); await sleep(800);
    await tap(175, 800);
    await waitPx(sessionShowing, 'second session screen');
    await sleep(1000); await tap(194, 803); await sleep(1500);               // finish one block so the checkpoint is not at the start
    await reload();
    await page.waitForSelector('canvas', { timeout: 60000 });
    img = await waitPx(i => near(px(i, 117, 172), BLUE, 30), 'recovery card with "Continue it"');
    await settle(null); await shot('recovery-offered');
    await tap(117, 172);
    await waitPx(i => !near(px(i, 40, 725), BLUE, 10) && !near(px(i, 117, 172), BLUE, 30), 'session screen after Continue');
    await sleep(1000); await shot('recovered-session');
    img = await endWorkout(); await shot('end-screen-recovered');
    await tapEndDone(img);
    img = await openHistory(); await shot('history-two-workouts');
    expect(near(px(img, 300, 490), WHITE, 3), 'History does not show the second (recovered) workout');

    // ---- Phase 4b: backup round trip -----------------------------------------------------------------------------------
    // the "Automatic progression" switch on Settings (on by default); the left end of its track is blue only when it is on
    const autoOn = im => near(px(im, 331, 454), BLUE);
    const openSettings = async () => { await goTab(345); return settle(null); };
    const scrollSettingsDown = async () => { await page.mouse.move(200, 400); await page.mouse.wheel(0, 1000); await sleep(800); return settle(null); };
    const blueRowY = (im, x, y0, y1) => { for (let y = y0; y < y1; y++) if (near(px(im, x, y), BLUE, 30)) return y; return -1; };
    img = await openSettings();
    expect(autoOn(img), 'Settings: Automatic progression should start switched on');
    img = await click(348, 454);                                           // switch it off (a setting that must survive)
    expect(!autoOn(img), 'Settings: Automatic progression did not switch off');
    await shot('settings-auto-off');
    await scrollSettingsDown();
    img = await click(195, 688);                                           // Open-source licences: the generated list, then browser Back
    let dark = 0; for (let y = 80; y < 200; y++) for (let x = 10; x < 380; x++) if (px(img, x, y).every(v => v < 90)) dark++;
    expect(dark > 300, `licences list did not render (${dark} dark pixels)`);
    await shot('licences');
    await page.evaluate(() => history.back()); await sleep(1500); await settle(null);
    await scrollSettingsDown(); await shot('settings-bottom');
    await click(195, 430);                                                 // Backup and restore (9.3: "Routines from a chatbot" is the row below it)
    await shot('backup-screen');
    const [download] = await Promise.all([page.waitForEvent('download', { timeout: 15000 }), page.mouse.click(86, 186)]);   // Export backup
    const backupFile = path.join(dir, 'calisthenics-backup.json');
    await download.saveAs(backupFile);
    expect(download.suggestedFilename() === 'calisthenics-backup.json', `download name ${download.suggestedFilename()}`);
    const backup = JSON.parse(fs.readFileSync(backupFile, 'utf8'));
    const payload = JSON.parse(backup.payload);
    expect(backup.formatVersion >= 1 && payload.sessions.length === 2, `backup content: ${backup.formatVersion}, ${payload.sessions && payload.sessions.length} sessions`);
    await sleep(800); await shot('backup-exported');

    // wipe ALL browser storage (localStorage + IndexedDB), reload: the app starts empty (onboarding) like a new device
    await page.evaluate(async () => {
      localStorage.clear(); sessionStorage.clear();
      const dbs = await indexedDB.databases();
      await Promise.all(dbs.map(d => new Promise(r => { const q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = q.onblocked = () => r(); })));
    });
    await reload();
    await page.waitForSelector('canvas', { timeout: 60000 });
    img = await waitPx(i => near(px(i, 305, 800), BLUE) && near(px(i, 5, 400), PAPER, 3), 'onboarding after the wipe');
    await shot('wiped-onboarding');
    await click(334, 800); await click(334, 800); await click(334, 800);
    for (let i = 1; i <= 6; i++) { await click(285, 182); await click(190, 420); await click(334, 800); }
    await click(334, 800); await click(307, 800);
    await waitPx(trainShowing, 'Train after the second onboarding');
    img = await openHistory(); await shot('history-wiped');
    expect(!near(px(img, 300, 420), WHITE, 3), 'History is not empty after wiping storage');
    img = await openSettings();
    expect(autoOn(img), 'the Automatic progression switch was not reset by the wipe');
    await scrollSettingsDown(); await shot('settings-bottom');
    await click(195, 430);                                                 // Backup and restore (9.3: "Routines from a chatbot" is the row below it)
    // Check a backup file. Playwright switches its file-chooser interception on asynchronously, when the first listener is
    // added: a click straight after that can open a real chooser nobody catches, which then blocks the next ones. So the
    // listener goes on first and stays on; the retry covers a click lost right after the screen change.
    let fileChooser = null;
    page.on('filechooser', () => {}); await sleep(1500);
    for (let attempt = 1; attempt <= 3 && !fileChooser; attempt++) {
      const chooser = page.waitForEvent('filechooser', { timeout: 8000 });
      await page.mouse.click(103, 244);
      try { fileChooser = await chooser; } catch (e) { await sleep(500); }
    }
    expect(fileChooser, 'no file chooser after 3 clicks on "Check a backup file"');
    await fileChooser.setFiles(backupFile);
    await sleep(1500); img = await settle(null); await shot('backup-checked');
    const restoreY = blueRowY(img, 40, 280, 700);
    expect(restoreY > 0, 'no Restore button after checking the backup file');
    await page.mouse.click(40, restoreY + 4); await sleep(1500); img = await settle(null); await shot('backup-restored');
    await tap(33, 32); await sleep(1000);                                  // Back to Settings (the nav bar is hidden on this screen)
    img = await openHistory(); await shot('history-restored');
    expect(near(px(img, 300, 420), WHITE, 3) && near(px(img, 300, 490), WHITE, 3), 'History was not restored (two workouts expected)');
    img = await openSettings();
    expect(!autoOn(img), 'the Automatic progression switch was not restored');
    await shot('settings-restored');

    // ---- Phase 5: offline reload (service worker) ----------------------------------------------------------------------
    await page.evaluate(() => navigator.serviceWorker.ready.then(() => 0));
    expect(await page.evaluate(() => !!navigator.serviceWorker.controller), 'no service worker controls the page');
    // Offline = the local server is shut down (Playwright's WebKit setOffline fails the navigation before the service worker
    // sees it). Against a live URL the server cannot be stopped: Chromium uses setOffline; WebKit checks the caches only.
    const cachesNow = await page.evaluate(async () => (await caches.keys()).sort());
    expect(cachesNow.some(n => n.startsWith('cal-shell-')) && cachesNow.some(n => n.startsWith('cal-media-')), `service worker caches missing: ${cachesNow}`);
    if (!server && engine === 'webkit') notes.push('webkit: live URL, offline reload not run (caches verified)');
    else {
      if (server) server.down = true; else await context.setOffline(true);
      await reload();
      await page.waitForSelector('canvas', { timeout: 60000 });
      const offlineEnd = Date.now() + 30000;
      for (;;) {
        img = await pixels();
        if (near(px(img, 40, 725), BLUE)) break;
        expect(Date.now() < offlineEnd, 'offline reload: the Train screen did not appear');
        await sleep(300);
      }
      await settle(null); await shot('offline-train');
      img = await openHistory(); await shot('offline-history');
      expect(near(px(img, 300, 420), WHITE, 3) && near(px(img, 300, 490), WHITE, 3), 'offline: History does not show the two workouts');
      if (server) server.down = false; else await context.setOffline(false);
    }
  } catch (e) {
    await shot('failure').catch(() => {});
    // is the page still producing frames (Compose draws on requestAnimationFrame), and which clips are in the DOM?
    const state = await Promise.race([sleep(5000).then(() => 'page did not answer within 5 s'), page.evaluate(() => new Promise(res => {
      let frames = 0; const t0 = performance.now();
      const tick = () => { frames++; if (performance.now() - t0 < 1000) requestAnimationFrame(tick); else res(JSON.stringify({ framesPerSecond: frames,
        clips: [...document.querySelectorAll('video')].map(v => ({ clip: v.dataset.calClip, ready: v.readyState, net: v.networkState, paused: v.paused, t: v.currentTime })) })); };
      requestAnimationFrame(tick);
    })).catch(err => `state unavailable: ${err.message}`)]);
    e.message += `\npage state at failure: ${state}`;
    classifyFailedRequests();
    if (errors.length) e.message += `\nconsole/page errors so far:\n${errors.join('\n')}`;
    throw e;
  } finally {
    classifyFailedRequests();
    await context.close(); await browser.close();
  }
  if (errors.length) throw new Error(`${engine} console/page errors:\n${errors.join('\n')}`);
  return { engine, steps: step, allowedConsoleErrors: allowed.map(a => a.id), benignAborts };
}

(async () => {
  if (!process.env.WEB_SMOKE_URL) expectDist();
  const live = process.env.WEB_SMOKE_URL;
  const server = live ? null : await serve();
  const base = live ? (live.endsWith('/') ? live : live + '/') : `http://127.0.0.1:${server.address().port}/`;
  const results = [], notes = [];
  let failed = false;
  for (const name of engines) {
    try { results.push(await run(name, name === 'webkit' ? webkit : chromium, base, server, notes)); }
    catch (e) { failed = true; console.error(e.message || e); results.push({ engine: name, error: String(e.message || e) }); }
  }
  if (server) { server.closeAllConnections(); server.close(); }
  fs.mkdirSync(outDir, { recursive: true });
  if (notes.length) results.push({ notes });
  fs.writeFileSync(path.join(outDir, 'results.json'), JSON.stringify(results, null, 2) + '\n');
  console.log(JSON.stringify(results, null, 2));
  process.exitCode = failed ? 1 : 0;
})();

function expectDist() {
  if (!fs.existsSync(path.join(dist, 'index.html'))) throw new Error(`No web build at ${dist}; run ./gradlew :web:wasmJsBrowserDistribution first`);
}
