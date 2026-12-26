'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');

const root = path.resolve(__dirname, '..');
const playwrightPath = process.env.PLAYWRIGHT_PATH;
assert(playwrightPath && fs.existsSync(playwrightPath), 'Set PLAYWRIGHT_PATH to existing playwright-core');
const { chromium } = require(playwrightPath);
const browserPath = process.env.CHROMIUM_PATH || path.join(os.homedir(), '.cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell');
assert(fs.existsSync(browserPath), `Chromium missing: ${browserPath}`);
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'sagi-browser-'));
fs.chmodSync(temporary, 0o700);
const statePath = path.join(temporary, '.local/share/sagi/estado.sqlite3');

const fixture = String.raw`
import sys, time
sys.path.insert(0, sys.argv[1])
from sagi import server, Unavailable
class Fake:
 label = 'SIMULADO — fixture local'
 def reply(self, text):
  if text in ('delay', 'normal'): time.sleep(2)
  if text == 'auth': raise Unavailable('Falha simulada de autenticação (401).')
  if text == 'rate': raise Unavailable('Falha simulada de limite (429).')
  if text == 'timeout': raise Unavailable('Falha simulada de timeout.')
  if text == 'network': raise Unavailable('Falha simulada de rede.')
  return 'Resposta simulada: '+text
s = server(Fake(), port=int(sys.argv[2]), estado_local=sys.argv[3])
print(s.server_port, flush=True)
s.serve_forever()
`;
function startServer(port = 0) {
  const child = spawn('python3', ['-I', '-B', '-c', fixture, root, String(port), statePath], { stdio: ['ignore', 'pipe', 'pipe'] });
  return new Promise((resolve, reject) => {
    let out = '', err = '';
    const timer = setTimeout(() => reject(new Error(`fixture startup timeout: ${err}`)), 10000);
    child.stdout.on('data', data => {
      out += data;
      const match = out.match(/^(\d+)\s*$/m);
      if (match) { clearTimeout(timer); resolve({ child, port: Number(match[1]) }); }
    });
    child.stderr.on('data', data => { err += data; });
    child.once('exit', code => { clearTimeout(timer); reject(new Error(`fixture exited ${code}: ${out} ${err}`)); });
  });
}
function stopServer(child) {
  if (!child || child.exitCode !== null) return Promise.resolve();
  return new Promise(resolve => { child.once('exit', resolve); child.kill('SIGTERM'); });
}
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const waitForState = (page, state) => page.waitForFunction(value => document.body.dataset.avatarState === value, state);
const postQuestion = async (page, text) => {
  await page.keyboard.press('/');
  await page.locator('#question').fill(text);
  await page.keyboard.press('Enter');
};
// Mouse events exercise pointer gestures, not native touchscreen delivery.
const pointerSwipe = async (page, from, to) => {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(to.x, to.y, { steps: 5 });
  await page.mouse.up();
};
const transforms = page => page.evaluate(() => ['head', 'torso', 'mouth', 'wingL', 'wingR'].map(id => document.getElementById(id).getAttribute('transform')));

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: browserPath, args: ['--no-sandbox'] });
  let serverState = await startServer();
  const failures = [];
  const observe = (page, label) => page.on('pageerror', error => failures.push(`${label}: ${error.message}`));
  try {
    for (const viewport of [{ width: 1366, height: 900 }, { width: 800, height: 1280 }, { width: 390, height: 844 }]) {
      for (const route of ['/', '/index.html']) {
        const page = await browser.newPage({ viewport });
        observe(page, `${viewport.width} ${route}`);
        await page.goto(`http://127.0.0.1:${serverState.port}${route}`);
        assert.equal(await page.title(), 'Sagi ↗');
        assert.match(await page.locator('#provider').textContent(), /SIMULADO/);
        await page.keyboard.press('h');
        assert.equal(await page.locator('#lab').getAttribute('aria-hidden'), 'false');
        assert.match(await page.locator('#resolution').textContent(), new RegExp(`${viewport.width} × ${viewport.height}`));
        await page.keyboard.press('h');
        await postQuestion(page, 'abrir painel');
        await page.waitForFunction(() => document.querySelector('#lab').getAttribute('aria-hidden') === 'false');
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#lab').getAttribute('aria-hidden'), 'true');
        await page.screenshot({ path: `/tmp/sagi-browser-${viewport.width}-${route === '/' ? 'root' : 'index'}.png` });
        await page.close();
      }
    }

    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    observe(page, 'main');
    await page.addInitScript(() => {
      window.SpeechRecognition = class { start() { this.onstart?.(); } abort() { this.onend?.(); } };
    });
    await page.goto(`http://127.0.0.1:${serverState.port}/`);
    await page.keyboard.press('v');
    await page.keyboard.press('v');
    await page.waitForFunction(() => document.querySelector('#micIndicator').hidden === false);
    await sleep(300);
    assert.equal(await page.locator('#micIndicator').isVisible(), true);
    await waitForState(page, 'listening');
    await page.keyboard.press('v');
    await page.waitForFunction(() => document.querySelector('#micIndicator').hidden);
    assert.notEqual(await page.evaluate(() => deriveAvatarState()), 'listening');

    const filePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    observe(filePage, 'file offline');
    await filePage.goto(`file://${path.join(root, 'index.html')}`);
    assert.equal(await filePage.title(), 'Sagi ↗');
    await filePage.keyboard.press('h');
    await filePage.keyboard.press('/');
    await filePage.locator('#question').fill('dormir');
    await filePage.keyboard.press('Enter');
    assert.match(await filePage.locator('#caption').textContent(), /Zzz/);
    await waitForState(filePage, 'sleep');
    await filePage.keyboard.press('/');
    await filePage.locator('#question').fill('acordar');
    await filePage.keyboard.press('Enter');
    await filePage.waitForFunction(() => document.querySelector('#caption').textContent.includes('Oi! Tô aqui.'));
    await filePage.keyboard.press('Escape');
    await filePage.waitForFunction(() => document.querySelector('#entry').hidden);
    await filePage.keyboard.press('h');
    await filePage.waitForFunction(() => document.querySelector('#lab').getAttribute('aria-hidden') === 'false');
    await filePage.close();

    // Keep normal timers for the suite. Clock exists only on this isolated sleep page.
    const sleepPage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    observe(sleepPage, 'sleep');
    await sleepPage.goto(`http://127.0.0.1:${serverState.port}/`);
    await sleepPage.clock.install();
    await sleepPage.evaluate(() => resetSleep());
    await sleepPage.clock.fastForward(121000);
    assert.equal(await sleepPage.evaluate(() => sleeping), true, 'sleep timer fires after elapsed time');
    await sleepPage.locator('#sprite').click();
    await sleepPage.waitForFunction(() => document.querySelector('#caption').textContent.includes('Tô aqui!'));
    assert.equal(await sleepPage.evaluate(() => sleeping), false);
    await sleepPage.clock.fastForward(3000);
    await sleepPage.keyboard.press('/');
    await sleepPage.locator('#question').fill('sleep-after-response');
    await sleepPage.keyboard.press('Enter');
    await sleepPage.waitForFunction(() => document.querySelector('#caption').textContent.includes('Pensando'));
    await sleepPage.keyboard.press('Escape');
    await sleepPage.waitForFunction(() => document.querySelector('#caption').textContent.includes('Pedido cancelado'));
    await sleepPage.clock.fastForward(121000);
    assert.equal(await sleepPage.evaluate(() => sleeping), true, 'sleep timer fires after elapsed time');
    await sleepPage.locator('#sprite').click();
    await sleepPage.waitForFunction(() => document.querySelector('#caption').textContent.includes('Tô aqui!'));
    await sleepPage.close();

    await page.keyboard.press('h');
    await page.waitForFunction(() => document.querySelector('#lab').getAttribute('aria-hidden') === 'false');
    await page.waitForFunction(() => !document.querySelector('#metrics').hidden);
    await page.waitForFunction(() => document.querySelector('#metricsState').textContent !== 'Carregando…');
    await page.locator('#metrics').waitFor({ state: 'visible' });
    assert.equal(await page.locator('#metrics').isVisible(), true);
    assert.match(await page.locator('#metricsState').textContent(), /Servidor disponível|Última coleta/);
    assert.match(await page.locator('#serverUptime').textContent(), /^\d/);
    assert.match(await page.locator('#serverCpu').textContent(), / s$/);
    await page.locator('#metricsSummary').click();
    assert.match(await page.locator('#historyState').textContent(), /Amostras a cada/);
    await page.locator('#history li').first().waitFor({ state: 'visible' });
    assert((await page.locator('#history li').count()) > 0, 'real local metrics history has rows');

    await page.route('**/metrics', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ uptime_s: 9, cpu_s: 0.4, rss_kib: 2048, history_ok: true, samples: [] }) }));
    await page.evaluate(() => loadMetrics());
    await page.waitForFunction(() => document.querySelector('#historyState').textContent === 'Histórico vazio.');
    await page.unroute('**/metrics');
    await page.route('**/metrics', route => route.fulfill({ status: 500, body: '{}' }));
    await page.evaluate(() => loadMetrics());
    await page.waitForFunction(() => document.querySelector('#metricsState').textContent === 'Servidor indisponível.');
    assert.match(await page.locator('#historyState').textContent(), /Histórico indisponível/);
    await page.unroute('**/metrics');
    await page.route('**/metrics', route => route.abort());
    await page.evaluate(() => loadMetrics());
    await page.waitForFunction(() => document.querySelector('#metricsState').textContent === 'Servidor indisponível.');
    await page.unroute('**/metrics');
    await page.evaluate(() => loadMetrics());
    await page.waitForFunction(() => /Servidor disponível|Última coleta/.test(document.querySelector('#metricsState').textContent));

    await page.keyboard.press('h');
    await page.keyboard.press('h');
    await waitForState(page, 'surprised');
    await page.waitForFunction(() => document.body.dataset.avatarState === 'idle');
    await page.keyboard.press('h');
    await page.waitForFunction(() => document.querySelector('#lab').getAttribute('aria-hidden') === 'true');
    await sleep(2200);
    await page.mouse.move(250, 400);
    await waitForState(page, 'curious');
    await postQuestion(page, 'normal');
    await waitForState(page, 'thinking');
    await waitForState(page, 'responding');
    assert.match(await page.locator('#caption').textContent(), /Resposta simulada: normal/);
    await sleep(2000);
    await page.locator('#sprite').click();
    await waitForState(page, 'happy');

    for (const [prompt, expected] of [['auth', /autenticação/], ['rate', /limite/], ['timeout', /timeout/], ['network', /rede/]]) {
      await postQuestion(page, prompt);
      await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Falha simulada'));
      assert.match(await page.locator('#caption').textContent(), expected);
      assert.match(await page.locator('#provider').textContent(), /SIMULADO/);
      await page.keyboard.press('h');
      assert.equal(await page.locator('#lab').getAttribute('aria-hidden'), 'false');
      await page.keyboard.press('h');
    }

    await postQuestion(page, 'delay');
    await waitForState(page, 'thinking');
    await page.keyboard.press('Escape');
    assert.match(await page.locator('#caption').textContent(), /Pedido cancelado/);
    await sleep(2200);
    assert.match(await page.locator('#caption').textContent(), /Pedido cancelado/);
    await postQuestion(page, 'after-cancel');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Resposta simulada: after-cancel'));

    const desktopGesture = await browser.newPage({ viewport: { width: 1366, height: 900 } });
    observe(desktopGesture, 'desktop gestures');
    await desktopGesture.goto(`http://127.0.0.1:${serverState.port}/`);
    const desktopSprite = await desktopGesture.locator('#sprite').boundingBox();
    await pointerSwipe(desktopGesture, { x: desktopSprite.x + desktopSprite.width / 2, y: desktopSprite.y + desktopSprite.height * .8 }, { x: desktopSprite.x + desktopSprite.width / 2, y: desktopSprite.y + desktopSprite.height * .2 });
    assert.equal(await desktopGesture.locator('#lab').getAttribute('aria-hidden'), 'false');
    await desktopGesture.locator('#sprite').click();
    assert.equal(await desktopGesture.locator('#lab').getAttribute('aria-hidden'), 'true');
    await desktopGesture.close();

    const spriteBox = await page.locator('#sprite').boundingBox();
    await pointerSwipe(page, { x: spriteBox.x + spriteBox.width / 2, y: spriteBox.y + spriteBox.height * .8 }, { x: spriteBox.x + spriteBox.width / 2, y: spriteBox.y + spriteBox.height * .2 });
    assert.equal(await page.locator('#lab').getAttribute('aria-hidden'), 'false', 'up swipe opens panel');
    await sleep(800);
    const bounds = await page.locator('#sprite').boundingBox();
    assert(bounds.x > 0 && bounds.x + bounds.width <= 390, 'panel avatar remains in viewport');
    await page.locator('#sprite').click();
    assert.equal(await page.locator('#lab').getAttribute('aria-hidden'), 'true', 'tap returns from compact panel');
    await pointerSwipe(page, { x: 300, y: 400 }, { x: 100, y: 400 });
    assert.equal(await page.locator('#entry').isHidden(), false, 'left swipe opens input');
    await page.keyboard.press('Escape');

    await page.emulateMedia({ reducedMotion: 'reduce' });
    await sleep(2500);
    const reducedA = await transforms(page);
    await sleep(500);
    assert.deepEqual(await transforms(page), reducedA);
    await page.evaluate(() => Object.defineProperty(document, 'hidden', { configurable: true, value: true }));
    await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    const hiddenA = await transforms(page);
    await sleep(500);
    assert.deepEqual(await transforms(page), hiddenA, 'fake hidden visibility remains static');
    await page.evaluate(() => Object.defineProperty(document, 'hidden', { configurable: true, value: false }));
    await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));

    await page.keyboard.press('h');
    await postQuestion(page, 'old-session');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Resposta simulada: old-session'));
    const oldPort = serverState.port;
    await stopServer(serverState.child);
    serverState = await startServer(oldPort);
    await postQuestion(page, 'stale-session');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Sessão reiniciada'));
    assert.match(await page.locator('#caption').textContent(), /Reabra ou recarregue/);
    await page.reload();
    assert.match(await page.locator('#provider').textContent(), /SIMULADO/);
    await postQuestion(page, 'fresh-session');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Resposta simulada: fresh-session'));

    await filePage.close().catch(() => {});
    assert.deepEqual(failures, [], 'pageerror events');
    console.log('PASS: routes, viewports, voice indicator, isolated clock sleep/wake, metrics, errors, cancellation, pointer swipes, reduced motion, session restart and file offline. Hidden visibility emulated; no tablet performance claim. Screenshots in /tmp.');
  } finally {
    await stopServer(serverState.child);
    await browser.close();
    fs.rmSync(temporary, { recursive: true, force: true });
  }
})().catch(error => { console.error(error.stack || error); process.exitCode = 1; });
