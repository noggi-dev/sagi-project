'use strict';

const assert = require('node:assert/strict');
const { spawn, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { pathToFileURL } = require('node:url');

const root = path.resolve(__dirname, '..');
const playwrightPath = process.env.PLAYWRIGHT_PATH;
assert(playwrightPath && fs.existsSync(playwrightPath), 'Set PLAYWRIGHT_PATH to existing playwright-core');
const { chromium } = require(playwrightPath);
const browserPath = process.env.CHROMIUM_PATH || path.join(os.homedir(), '.cache/ms-playwright/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell');
assert(fs.existsSync(browserPath), `Chromium missing: ${browserPath}`);
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'sagi-browser-'));
fs.chmodSync(temporary, 0o700);

const fixture = String.raw`
import sys, time, os, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import sagi
from sagi import server, Unavailable
os.environ['GROQ_API_KEY']='synthetic-groq-browser'
if sys.argv[8]=='gemini': os.environ['GEMINI_API_KEY']='synthetic-gemini-browser'
else: os.environ.pop('GEMINI_API_KEY',None)
class Fake:
 label = 'SIMULADO - fixture local'
 mode = 'offline'
 model = None
 key = None
 def reply(self, text):
  if text in ('delay', 'normal'): time.sleep(2)
  if text == 'auth': raise Unavailable('Falha simulada de autenticação (401).')
  if text == 'rate': raise Unavailable('Falha simulada de limite (429).')
  if text == 'timeout': raise Unavailable('Falha simulada de timeout.')
  if text == 'network': raise Unavailable('Falha simulada de rede.')
  return 'Resposta simulada: '+text
if sys.argv[5] == 'key': os.environ['NVIDIA_API_KEY'] = 'synthetic-browser-key'
else: os.environ.pop('NVIDIA_API_KEY', None)
from unittest.mock import patch
real_post = sagi.post
def simulated_post(url, payload, headers, timeout=90):
 with Path(sys.argv[4]).open('a') as log: log.write(json.dumps(payload['model'])+'\n')
 text=payload['messages'][-1]['content']
 if text == 'modelo retirado':
  with patch.object(sagi.urllib.request, 'build_opener') as opener:
   opener.return_value.open.side_effect = sagi.urllib.error.HTTPError(url, 410, 'gone', {}, None)
   return real_post(url, payload, headers, timeout)
 if text == 'delay': time.sleep(2)
 return {'choices':[{'message':{'content':'Resposta simulada: '+text+' · '+payload['model']}}]}
sagi.post = simulated_post
from companion import Link
import threading, tempfile
folder=Path(tempfile.mkdtemp(dir=Path(sys.argv[4]).parent))
pc=Link(folder/'pc',desktop=True,port=0)
pc.start('127.0.0.1')
class LocalTablet(Link):
 def action(self,body):
  if body=={'action':'discover'}:return dict(self.snapshot(),candidates=['192.168.1.8'])
  return super().action(body)
 def start(self, address):
  assert address=='192.168.1.8'
  super().start('127.0.0.1')
 def snapshot(self):
  return {**super().snapshot(),'address':'192.168.1.8'}
pad=LocalTablet(folder/'pad',port=pc.port)
def controls():
 return json.loads(Path(sys.argv[6]).read_text())
def synthetic_launch(tool,query):
 choice=controls()
 with Path(sys.argv[7]).open('a') as log:
  log.write(json.dumps({'tool':tool,'request_id':pc.snapshot()['request_id'],
   'query_matches':query==choice.get('query',''),'network_thread':threading.current_thread() is pc.worker})+'\n')
 if choice.get('launch')=='exception':raise RuntimeError('Falha sintética')
 return choice.get('launch')=='success'
pc.launch=synthetic_launch
def desktop_user():
 while True:
  state=pc.snapshot()
  try:
   if state['code'] and not state['confirmed']: pc.approve(state['code'])
   choice=controls()
   decision=choice.get('decision','deny')
   if state['state']=='disconnected' and choice.get('restart'):pc.start('127.0.0.1')
   if state['demo']=='pending':
    if decision=='disconnect':pc.stop()
    elif decision!='hold':pc.decide(decision,request_id=state['request_id'])
  except ValueError: pass
  time.sleep(.05)
threading.Thread(target=desktop_user,daemon=True).start()
s = server(Fake(), port=int(sys.argv[2]), estado_local=sys.argv[3], link=pad)
print(s.server_port, flush=True)
s.serve_forever()
`;
const inferenceLog=path.join(temporary, 'inference.log');
const inferenceCount=()=>fs.existsSync(inferenceLog)?fs.readFileSync(inferenceLog,'utf8').trim().split('\n').filter(Boolean).length:0;
let fixtureSerial=0;
function startServer(port = 0, keyAvailable = true, geminiAvailable = false, localState = true, existingState) {
  const name=path.join(temporary,'desktop-'+(++fixtureSerial));
  const statePath=existingState||path.join(name,'estado.sqlite3');
  const controlFile=name+'.json',launchLog=name+'.launch.log',serviceLog=name+'.service.log';
  fs.writeFileSync(controlFile,JSON.stringify({decision:'deny',launch:'success'}),{mode:0o600});
  const child = spawn('python3', ['-I', '-B', '-c', fixture, root, String(port), localState?statePath:'', inferenceLog, keyAvailable?'key':'no-key',controlFile,launchLog,geminiAvailable?'gemini':'no-gemini'], { stdio: ['ignore', 'pipe', 'pipe'] });
  return new Promise((resolve, reject) => {
    let out = '', err = '';
    const timer = setTimeout(() => reject(new Error(`fixture startup timeout: ${err}`)), 10000);
    child.stdout.on('data', data => {
      out += data;
      const match = out.match(/^(\d+)\s*$/m);
      if (match) { clearTimeout(timer); resolve({ child, port: Number(match[1]), controlFile, launchLog, serviceLog, statePath }); }
    });
    child.stderr.on('data', data => { err += data; fs.appendFileSync(serviceLog,data,{mode:0o600}); });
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
const reopenPanel=async page=>{await page.locator('#sprite').focus();if(await page.locator('#lab').getAttribute('aria-hidden')==='false')await page.keyboard.press('h');await page.keyboard.press('h');await page.waitForFunction(()=>!settingsRequest)};
const transforms = page => page.evaluate(() => ['head', 'torso', 'mouth', 'wingL', 'wingR'].map(id => document.getElementById(id).getAttribute('transform')));

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: browserPath, args: ['--no-sandbox'] });
  let serverState = await startServer();
  const failures = [];
  const observe = (page, label) => page.on('pageerror', error => failures.push(`${label}: ${error.message}`));
  try {
    if(process.argv.includes('--local-only')){await localFlow(browser,serverState,failures);assert.deepEqual(failures,[]);return}
    if(process.argv.includes('--actions-only')){await actionsFlow(browser,serverState,failures);await notebookFlow(browser,failures);assert.deepEqual(failures,[]);return}
	if(process.argv.includes('--notebook-only')){await notebookFlow(browser,failures);assert.deepEqual(failures,[]);return}
    await actionsFlow(browser,serverState,failures);
    await notebookFlow(browser,failures);
    if(process.argv.includes('--settings-only')){await settingsFlow(browser,serverState,failures);assert.deepEqual(failures,[]);return}
    if(process.argv.includes('--memory-only')){await memoryFlow(browser,serverState,failures);assert.deepEqual(failures,[]);return}
    const voiceServer=await startServer();
    try{await voiceFlow(browser,voiceServer,failures)}finally{await stopServer(voiceServer.child)}
    if(process.argv.includes('--voice-only')){assert.deepEqual(failures,[]);return}
    await deviceFlow(browser,serverState,failures);
    if(process.argv.includes('--devices-only')){assert.deepEqual(failures,[]);return}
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
    assert.equal(await filePage.locator('#settingsForm').isVisible(),false);
    assert.match(await filePage.locator('#settingsActive').textContent(),/Arquivo offline/);
    await filePage.keyboard.press('h');
    assert.equal(await filePage.locator('#keyForm').isVisible(),false);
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
    await sleepPage.locator('#question').fill('delay');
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

    await page.route('**/metrics',route=>route.fulfill({json:{history_ok:true,samples:[{at:1,battery_pct:17}]}}));
    await page.evaluate(()=>loadMetrics());
    assert.match(await page.locator('#metricsState').textContent(),/desatualizada/);
    await page.unroute('**/metrics');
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
    serverState = await startServer(oldPort,true,false,true,serverState.statePath);
    await postQuestion(page, 'stale-session');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Sessão reiniciada'));
    assert.match(await page.locator('#caption').textContent(), /Reabra ou recarregue/);
    if(await page.locator('#lab').getAttribute('aria-hidden')==='false')await page.keyboard.press('h');
    await page.keyboard.press('h');
    await page.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('Sessão reiniciada'));
    await page.reload();
    assert.match(await page.locator('#provider').textContent(), /SIMULADO/);
    await postQuestion(page, 'fresh-session');
    await page.waitForFunction(() => document.querySelector('#caption').textContent.includes('Resposta simulada: fresh-session'));

    await filePage.close().catch(() => {});
    await settingsFlow(browser,serverState,failures);
    await memoryFlow(browser,serverState,failures);
    const localServer=await startServer();
    try{await localFlow(browser,localServer,failures)}finally{await stopServer(localServer.child)}
    assert.deepEqual(failures, [], 'pageerror events');
    console.log('PASS: routes, viewports, voice indicator, isolated clock sleep/wake, metrics, errors, cancellation, pointer swipes, reduced motion, session restart and file offline. Hidden visibility emulated; no tablet performance claim. Screenshots in /tmp.');
  } finally {
    await stopServer(serverState.child);
    await browser.close();
    fs.rmSync(temporary, { recursive: true, force: true });
  }
})().catch(error => { console.error(error.stack || error); process.exitCode = 1; });


async function settingsFlow(browser,serverState,failures){
 for(const width of [320,390,800,1366]){
  const page=await browser.newPage({viewport:{width,height:900}});
  page.on('pageerror',e=>failures.push('settings '+e.message));
  await page.goto(`http://127.0.0.1:${serverState.port}/index.html`);
  await page.keyboard.press('h');
  await page.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('Ativo confirmado:'));
  await page.locator('#settingsMode').selectOption('nvidia');
  assert.equal(await page.locator('#settingsModel').inputValue(),'nvidia/nemotron-3.5-lightning-30b-a3b');
  const before=inferenceCount();
  const keyField=page.locator('#nvidiaKey');
  assert.equal(await keyField.getAttribute('type'),'password');
  assert.equal(await keyField.inputValue(),'');
  await keyField.fill('synthetic-credential-for-browser');
  await page.locator('#saveKey').click();
  await page.waitForFunction(()=>document.getElementById('keyStatus').textContent.includes('recebida'));
  assert.equal(await keyField.inputValue(),'');
  assert.equal(await page.locator('#settingsMode').inputValue(),'nvidia');
  assert(!((await page.content()).includes('synthetic-credential-for-browser')));
  assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
  await page.locator('#settingsApply').click();
  assert.match(await page.locator('#settingsStatus').textContent(),/Confirme acesso/);
  await page.locator('#trialConfirmed').check();
  await page.locator('#settingsApply').click();
  await page.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('Modelo selecionado'));
  assert.match(await page.locator('#provider').textContent(),/NVIDIA/);
  assert.equal(await keyField.isDisabled(),true);
  assert.equal(inferenceCount(),before,'selecionar não pode executar inferência');
  await page.locator('#settingsModel').selectOption('nvidia/nemotron-3.5-bolt-e4b');
  assert.equal(await page.locator('#trialConfirmed').isChecked(),false);
  await page.locator('#settingsModel').selectOption('custom');
  await page.locator('#settingsCustom').fill('nvidia/invalido:teste');
  await page.locator('#trialConfirmed').check();await page.locator('#settingsApply').click();
  assert.match(await page.locator('#settingsStatus').textContent(),/ID NVIDIA válido/);
  await page.locator('#settingsCustom').fill('nvidia/test-custom');
  await page.locator('#settingsCustom').press('h');
  await page.locator('#settingsCustom').press('v');
  assert.equal(await page.locator('#lab').getAttribute('aria-hidden'),'false');
  assert.equal(await page.locator('#micIndicator').isVisible(),false);
  await page.locator('#settingsCustom').fill('nvidia/test-custom');
  assert.equal(await page.locator('#trialConfirmed').isChecked(),false);
  await page.locator('#trialConfirmed').check();await page.locator('#settingsApply').click();
  await page.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('nvidia/test-custom'));
  assert.equal(inferenceCount(),before);
  assert(await page.evaluate(()=>document.getElementById('lab').scrollWidth<=innerWidth),'painel sem overflow horizontal');
  await page.screenshot({path:`/tmp/sagi-model-settings-${width}.png`});
  await page.locator('#settingsTalk').click();
  assert.equal(await page.locator('#entry').isVisible(),true);
  await page.locator('#question').fill('teste visual');await page.keyboard.press('Enter');
  await page.waitForFunction(()=>document.getElementById('caption').textContent.includes('Resposta simulada: teste visual'));
  assert.match(await page.locator('#caption').textContent(),/nvidia\/test-custom/);
  assert.equal(inferenceCount(),before+1);
  if(width===390){
   const stale=await browser.newPage();await stale.goto(`http://127.0.0.1:${serverState.port}/`);
   await reopenPanel(page);
   await page.locator('#settingsModel').selectOption('nvidia/nemotron-3.5-bolt-e4b');
   await page.locator('#trialConfirmed').check();await page.locator('#settingsApply').click();
   await page.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('nvidia/nemotron-3.5-bolt-e4b'));
   const prior=inferenceCount();await page.locator('#settingsTalk').click();
   await page.locator('#question').fill('modelo retirado');await page.keyboard.press('Enter');
   await page.waitForFunction(()=>document.getElementById('caption').textContent.includes('HTTP 410'));
   assert.match(await page.locator('#caption').textContent(),/bolt-e4b.*painel/);
   assert.doesNotMatch(await page.locator('#caption').textContent(),/tente depois/);
   await reopenPanel(page);
   assert.equal(await page.locator('#settingsModel').inputValue(),'nvidia/nemotron-3.5-bolt-e4b');
   assert.equal(inferenceCount(),prior+1);
   const n=inferenceCount();await postQuestion(stale,'pergunta de aba antiga');
   await stale.waitForFunction(()=>document.getElementById('caption').textContent.includes('outra aba'));
   assert.equal(inferenceCount(),n,'aba antiga não pode enviar pergunta ao modelo novo');
   await stale.close();
  }
  await reopenPanel(page);
  await page.locator('#settingsMode').selectOption('offline');await page.locator('#settingsApply').click();
  await page.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('Modo offline aplicado'),null,{timeout:5000}).catch(async error=>{console.error('settings failure',width,await page.evaluate(()=>({status:document.getElementById('settingsStatus').textContent,mode:document.getElementById('settingsMode').value,label:document.getElementById('provider').textContent,busy,settingsBusy,pending:!!settingsRequest})));throw error});
  await page.reload();await page.keyboard.press('h');
  await page.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('Local · sem modelo'));
  if(width===390){
   await page.route('**/settings',route=>route.request().method()==='POST'?route.abort():route.continue());
   await page.locator('#settingsMode').selectOption('nvidia');await page.locator('#trialConfirmed').check();await page.locator('#settingsApply').click();
   await page.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('escolha pode ter sido aplicada'));
   assert.equal(await page.locator('#settingsApply').isEnabled(),true);
   assert.match(await page.locator('#settingsActive').textContent(),/Local · sem modelo/);
   await page.unroute('**/settings');
  }
  await page.close();
 }
 const pg=await browser.newPage({viewport:{width:390,height:844}});
 pg.setDefaultTimeout(5000);pg.on('pageerror',e=>failures.push(e.message));
 const field=id=>pg.locator('#'+id),has=(id,text)=>pg.waitForFunction(([i,s])=>document.getElementById(i).textContent.includes(s),[id,text]);
 await pg.goto(`http://127.0.0.1:${serverState.port}/`);await pg.keyboard.press('h');await has('settingsActive','Local');
 await field('settingsMode').selectOption('gemini');await field('trialConfirmed').check();await field('settingsApply').click();await has('settingsStatus','Chave Gemini ausente');
 await field('settingsMode').selectOption('groq');await field('settingsCustom').fill('test-groq');
 await field('addProfile').click();await has('settingsStatus','Perfil salvo');
 await field('trialConfirmed').check();await field('settingsApply').click();await has('settingsActive','GroqCloud');
 pg.once('dialog',d=>d.accept());await field('profileTest').click();await has('profileResult','Texto recebido');
 await field('allowLocal').check();await has('settingsStatus','Preferência atualizada');
 await field('settingsMode').selectOption('offline');await field('settingsApply').click();await has('settingsActive','Local');
 await field('settingsMode').selectOption('groq');assert.equal(await field('settingsModel').inputValue(),'test-groq');
 pg.once('dialog',d=>d.accept());await field('removeProfile').click();await has('settingsStatus','Perfil removido');
 await pg.close();
 let noKey=await startServer(0,false);
 try{
  const p=await browser.newPage({viewport:{width:390,height:844}});await p.goto(`http://127.0.0.1:${noKey.port}/`);await p.keyboard.press('h');
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('ausente'));
  await p.locator('#settingsMode').selectOption('nvidia');await p.locator('#trialConfirmed').check();await p.locator('#settingsApply').click();
  await p.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('Chave NVIDIA ausente'));
  assert.match(await p.locator('#settingsActive').textContent(),/SIMULADO/);
  const key=p.locator('#nvidiaKey'),before=inferenceCount();
  await key.fill('short');await key.press('Enter');
  assert.match(await p.locator('#keyStatus').textContent(),/Confira/);
  assert.equal(await key.inputValue(),'');
  await key.fill('synthetic-temporary-credential');await key.press('Enter');
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('configurada'));
  assert.equal(await key.inputValue(),'');assert.equal(await p.locator('#trialConfirmed').isChecked(),false);
  await p.goto(`http://127.0.0.1:${noKey.port}/index.html`);await p.keyboard.press('h');
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('configurada'));
  assert.equal(await key.inputValue(),'');
  await p.locator('#removeKey').click();
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('ausente'));
  await key.fill('synthetic-not-submitted');await p.locator('#sprite').click();
  assert.equal(await key.inputValue(),'');
  await p.keyboard.press('h');await p.waitForFunction(()=>!settingsRequest);
  await p.route('**/settings/key',r=>r.abort());
  await key.fill('synthetic-network-error');await p.locator('#saveKey').click();
  await p.waitForFunction(()=>document.getElementById('keyStatus').textContent.includes('Reabra'));
  assert.equal(await key.inputValue(),'');assert.equal(inferenceCount(),before);
  await p.unroute('**/settings/key');
  await key.fill('synthetic-until-restart');await p.locator('#saveKey').click();
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('configurada'));
  await stopServer(noKey.child);noKey=await startServer(noKey.port,false,false,true,noKey.statePath);
  await p.reload();await p.keyboard.press('h');
  await p.waitForFunction(()=>document.getElementById('settingsKey').textContent.includes('ausente'));
  assert.equal(await key.inputValue(),'');
  await p.close();
 }finally{await stopServer(noKey.child)}
 console.log('PASS: escolha visual, confirmação por modelo, ID custom, cadastro e remoção da chave de sessão, reinício, troca offline, labels e aba antiga sem inferência.');
}

async function deviceFlow(browser,server,failures){
  const initialCalls=inferenceCount();
  const page=await browser.newPage({viewport:{width:800,height:1280}});
  page.on('pageerror',error=>failures.push(error.message));
  page.setDefaultTimeout(9000);
  const el=id=>page.locator('#'+id);
  const state=value=>page.waitForFunction(s=>document.getElementById('devices').dataset.state===s,value);
  await page.goto(`http://127.0.0.1:${server.port}/index.html`);
  await postQuestion(page,'Sagi, conecta no meu notebook');
  await state('disconnected');
  assert.equal(await el('lab').getAttribute('aria-hidden'),'false');
  assert.equal(await el('peerName').textContent(),'Notebook');
  await el('findPeer').click();await page.locator('#candidates button').click();
  assert.equal(await el('peerAddress').inputValue(),'192.168.1.8');
  assert.equal(await el('devices').getAttribute('data-state'),'disconnected');
  for(const [width,height] of [[800,1280],[1280,800],[844,390],[533,648],[320,568]]){
    await page.setViewportSize({width,height});
    await el('connect').scrollIntoViewIfNeeded();
    assert(await el('lab').evaluate(e=>e.scrollWidth<=e.clientWidth));
    const button=await el('connect').boundingBox();assert(button.height>=44&&button.x>=0&&button.x+button.width<=width);
  }
  await page.setViewportSize({width:533,height:648});
  await el('peerAddress').fill('https://example.invalid');await el('connect').click();
  await page.waitForFunction(()=>document.getElementById('linkInfo').textContent.includes('IPv4 privado'));
  await el('peerAddress').fill('192.168.1.8');await el('connect').click();await state('comparing');
  assert.match(await el('pairCode').textContent(),/^\d{3} \d{3} \d{3}$/);
  assert.equal(await el('demoRequest').isVisible(),false);
  await el('disconnect').click();await state('disconnected');
  await el('connect').click();await state('comparing');
  await el('approve').click();await state('connected');
  assert.match(await el('peerName').textContent(),/Linux/);
  await page.locator('#permissions summary').click();await el('sampleTool').click();await el('denyTool').click();
  await page.waitForFunction(()=>document.getElementById('toolResult').textContent.includes('recusado'));
  await el('sampleTool').click();await el('approveTool').click();
  await page.waitForFunction(()=>document.getElementById('toolResult').textContent.includes('Conteúdo do exemplo'));
  await el('demoRequest').click();await el('approveTool').click();
  await page.waitForFunction(()=>document.getElementById('demoState').dataset.state==='denied');
  await el('disconnect').click();await state('disconnected');
  assert.equal(await el('connect').textContent(),'Reconectar');
  await el('connect').click();await state('connected');
  await page.goto(`http://127.0.0.1:${server.port}/`);await page.keyboard.press('h');await state('connected');
  page.once('dialog',dialog=>dialog.accept());await el('forget').click();await state('disconnected');
  assert.equal(await el('forget').isVisible(),false);
  await page.keyboard.press('Escape');
  await page.locator('#sprite').click();
  assert.equal(inferenceCount(),initialCalls,'pareamento e ferramentas locais não chamam um modelo');
  await page.close();
  console.log('PASS: pareamento TLS em loopback, recusa, reconexão, revogação, demonstração negada, retrato e paisagem.');
}

async function memoryFlow(browser,server,failures){
 const p=await browser.newPage({viewport:{width:390,height:844}});p.setDefaultTimeout(6000);
 p.on('pageerror',e=>failures.push(e.message));
 const id=k=>p.locator('#'+k),visible=s=>p.getByText(s,{exact:true}).waitFor();
 await p.goto(`http://127.0.0.1:${server.port}/`);await p.keyboard.press('h');await id('notes').waitFor();
 await id('editTitle').click();await id('noteText').fill('texto sintético curto');await id('noteForm').locator('button.primary').click();await visible('texto sintético curto');
 await p.getByText('Corrigir',{exact:true}).click();await id('noteText').fill('texto corrigido');await id('noteForm').locator('button.primary').click();await visible('texto corrigido');
 await id('searchNotes').fill('inexistente');await id('searchNotes').press('Enter');await p.waitForFunction(()=>document.getElementById('noteList').childElementCount===0);
 await id('searchNotes').fill('CORRIGIDO');await id('searchNotes').press('Enter');await visible('texto corrigido');
 p.once('dialog',d=>d.accept());const dl=p.waitForEvent('download');await id('downloadNotes').click();const file=await dl;
 assert.equal(JSON.parse(fs.readFileSync(await file.path(),'utf8'))[0].text,'texto corrigido');
 await id('settingsMode').selectOption('groq');await id('settingsCustom').fill('fixture');await id('trialConfirmed').check();await id('settingsApply').click();
 await p.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('GroqCloud'));
 p.once('dialog',d=>d.accept());await p.getByText('Usar uma vez',{exact:true}).click();await id('question').fill('teste de contexto');await id('question').press('Enter');
 await p.waitForFunction(()=>document.getElementById('caption').textContent.includes('texto corrigido'));
 await postQuestion(p,'novo pedido');await p.waitForFunction(()=>document.getElementById('caption').textContent.includes('novo pedido'));
 assert.doesNotMatch(await id('caption').textContent(),/texto corrigido/);
 await p.goto(`http://127.0.0.1:${server.port}/index.html`);await p.keyboard.press('h');await visible('texto corrigido');
 p.once('dialog',d=>d.accept());await p.getByText('Apagar',{exact:true}).click();await p.waitForFunction(()=>!document.getElementById('noteList').childElementCount);
 await id('settingsMode').selectOption('offline');await id('settingsApply').click();await p.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('Local'));
 await p.close();console.log('PASS: memória, correção, exportação, busca, contexto único, troca de rota e exclusão.');
}

async function voiceFlow(browser,server,failures){
 const p=await browser.newPage({viewport:{width:390,height:844},hasTouch:true});p.setDefaultTimeout(5000);
 p.on('pageerror',e=>failures.push(e.message));
 await p.addInitScript(()=>{
  window.SpeechRecognition=class {start(){window.mockMicStarts=(window.mockMicStarts||0)+1;window.mockMic=this;this.onstart()}abort(){this.onend()}};
  window.SpeechSynthesisUtterance=class{constructor(text){this.text=text}};
  Object.defineProperty(window,'speechSynthesis',{value:{getVoices(){return [{lang:'pt-BR',localService:false},{lang:'pt-BR',localService:true}]},addEventListener(){},speak(u){window.mockOut=u;u.onstart()},cancel(){window.mockOut=null}}});
 });
 await p.goto(`http://127.0.0.1:${server.port}/`);await p.keyboard.press('h');
 for(const [width,height] of [[800,1280],[533,669],[1280,800],[320,568]]){
  await p.setViewportSize({width,height});await p.waitForTimeout(400);
  await p.locator('#settingsForm').waitFor();
  for(const target of ['voice','memory','settings']){
   const link=p.locator(`#panelNav a[href="#${target}"]`);await link.click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),target);
   assert(await p.locator('#lab').evaluate(e=>e.scrollWidth<=e.clientWidth));
   assert(await p.evaluate(()=>document.body.classList.contains('lab')));
   const panel=await p.locator('#lab').boundingBox(),section=await p.locator('#'+target).boundingBox(),avatar=await p.locator('#sprite').boundingBox();
   assert(section.y>=panel.y-1&&section.y<panel.y+panel.height);
   assert(avatar.x>=0&&avatar.y>=panel.y+panel.height&&avatar.x+avatar.width<=width&&avatar.y+avatar.height<=height,JSON.stringify({width,height,panel,avatar}));
  }
  await p.locator('#panelNav a[href="#voice"]').focus();await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'voice');await p.keyboard.press('Enter');
  assert(await p.evaluate(()=>document.body.classList.contains('lab')));
  await p.locator('#forgetVoice').focus();await p.keyboard.press('Space');
  assert(await p.evaluate(()=>document.body.classList.contains('lab')));
  await p.locator('#panelNav a[href="#settings"]').click();
  await p.locator('#settingsApply').scrollIntoViewIfNeeded();assert(await p.locator('#settingsApply').isVisible());
  const apply=await p.locator('#settingsApply').boundingBox();assert(apply.x>=0&&apply.x+apply.width<=width&&apply.height>=44);
 }
 await p.setViewportSize({width:800,height:400});
 for(const gesture of ['keyboard','hold']){
  await p.locator('#forgetVoice').click();await p.locator('#sprite').focus();
  const starts=await p.evaluate(()=>window.mockMicStarts||0);
  const listen=async()=>{
   if(gesture==='keyboard')await p.keyboard.press('v');
   else{const box=await p.locator('#sprite').boundingBox();await p.mouse.move(box.x+box.width/2,box.y+box.height/2);await p.mouse.down();await p.waitForTimeout(700);await p.mouse.up()}
  };
  await listen();
  assert.equal(await p.locator('#lab').getAttribute('aria-hidden'),'true');
  await p.waitForFunction(()=>{const e=document.getElementById('caption'),s=getComputedStyle(e);return s.display!=='none'&&s.visibility==='visible'&&Number(s.opacity)===1});
  assert.match(await p.locator('#caption').textContent(),/navegador pode enviar áudio.*servidor/s);
  const box=await p.locator('#caption').boundingBox();assert(box&&box.width>0&&box.height>0&&box.y>=0&&box.y+box.height<=400);
  assert.equal(await p.evaluate(()=>window.mockMicStarts||0),starts,'aviso visível antes de iniciar microfone');
  assert.equal(await p.locator('#micIndicator').isVisible(),false);
  await listen();assert.equal(await p.evaluate(()=>window.mockMicStarts),starts+1);
  await p.locator('#micIndicator').click();await p.locator('#sprite').focus();await p.keyboard.press('h');
 }
 await p.locator('#forgetVoice').click();
 await p.setViewportSize({width:390,height:844});await p.locator('#speakReplies').check();await p.locator('#sprite').click();
 await p.keyboard.press('v');await p.keyboard.press('v');await p.locator('#micIndicator').waitFor();
 await p.evaluate(()=>window.mockMic.onerror({error:'not-allowed'}));assert.match(await p.locator('#caption').textContent(),/negada/);
 await p.keyboard.press('v');await p.evaluate(()=>window.mockMic.onerror({error:'network'}));assert.match(await p.locator('#caption').textContent(),/rede/);
 await p.keyboard.press('v');await p.evaluate(()=>window.mockMic.onresult({results:[[{transcript:'oi'}]]}));
 await p.locator('#stopSpeech').waitFor();assert(await p.evaluate(()=>window.mockOut.voice.localService));
 await p.locator('#stopSpeech').tap();assert.equal(await p.evaluate(()=>window.mockOut),null);await p.locator('#sprite').focus();
 await p.keyboard.press('v');let sent=0;p.on('request',r=>{if(r.url().endsWith('/chat'))sent++});
 await p.evaluate(()=>window.mockMic.onresult({results:[[{transcript:'pergunta por voz'}]]}));
 assert.equal(await p.locator('#question').inputValue(),'pergunta por voz');assert.equal(sent,0);
 await p.keyboard.press('Escape');assert.equal(await p.locator('#question').inputValue(),'');
 assert.equal(await p.locator('#sendVoice').isVisible(),false);assert.equal(sent,0);
 await p.keyboard.press('/');assert.equal(await p.locator('#question').inputValue(),'');await p.keyboard.press('Escape');
 await p.keyboard.press('v');await p.evaluate(()=>window.mockMic.onresult({results:[[{transcript:'pergunta por voz'}]]}));
 await p.locator('#question').fill('pergunta revisada');await p.locator('#sendVoice').tap();
 await p.waitForFunction(()=>window.mockOut?.text.includes('pergunta revisada'));
 assert.equal(sent,1);assert.match(await p.locator('#caption').textContent(),/revisada/);
 await p.locator('#muteSpeech').tap();assert.equal(await p.locator('#speakReplies').isChecked(),false);await p.locator('#sprite').focus();
 await p.keyboard.press('v');await p.locator('#micIndicator').tap();assert.equal(await p.locator('#micIndicator').isVisible(),false);
 await p.keyboard.press('h');
 await p.waitForFunction(()=>/^(Modo offline\.|Modelo ativo confirmado)/.test(document.getElementById('settingsStatus').textContent));
 const choose=async(page,model)=>{
  await page.locator('#settingsMode').selectOption('groq');await page.locator('#settingsModel').selectOption('custom');
  await page.locator('#settingsCustom').fill(model);await page.locator('#trialConfirmed').check();await page.locator('#settingsApply').click();
  await page.waitForFunction(value=>document.getElementById('settingsActive').textContent.includes(value),model);
 };
 await choose(p,'voice-review-one');await p.locator('#settingsTalk').click();
 const other=await browser.newPage();other.setDefaultTimeout(5000);other.on('pageerror',e=>failures.push(e.message));
 try{
  await other.goto(`http://127.0.0.1:${server.port}/`);await other.keyboard.press('h');
  await other.waitForFunction(()=>document.getElementById('settingsActive').textContent.includes('voice-review-one'));
  const typedRoute=await p.locator('#route').textContent(),beforeTyped=sent,beforeInference=inferenceCount();
  await p.locator('#question').fill('revisão digitada não enviada');await choose(other,'voice-review-two');
  await p.evaluate(()=>window.dispatchEvent(new Event('focus')));
  await p.waitForFunction(()=>document.getElementById('provider').textContent.includes('voice-review-two'));
  assert.equal(await p.locator('#route').textContent(),typedRoute,'refresh não troca destinatário exibido na revisão');
  await p.locator('#question').press('Enter');assert.match(await p.locator('#caption').textContent(),/alterado durante a revisão.*Nada enviado/);
  assert.equal(sent,beforeTyped);assert.equal(inferenceCount(),beforeInference);
  const review=async text=>{await p.locator('#sprite').focus();await p.keyboard.press('v');await p.evaluate(transcript=>window.mockMic.onresult({results:[[{transcript}]]}),text);await p.locator('#sendVoice').waitFor()};
  await review('revisão de voz antiga');assert.match(await p.locator('#route').textContent(),/voice-review-two/);
  await choose(other,'voice-review-three');
  const rejected=p.waitForResponse(r=>r.url().endsWith('/chat'));
  await p.locator('#question').press('Enter');const response=await rejected;
  assert.equal(response.status(),409);assert.match(response.request().headers()['x-sagi-provider'],/voice-review-two/);
  await p.waitForFunction(()=>document.getElementById('caption').textContent.includes('outra aba'));
  assert.equal(sent,beforeTyped+1);assert.equal(inferenceCount(),beforeInference,'servidor recusa aba antiga sem inferência');
  await review('revisão de voz com refresh');const voiceRoute=await p.locator('#route').textContent();
  await p.evaluate(()=>window.dispatchEvent(new Event('focus')));
  await p.waitForFunction(()=>document.getElementById('provider').textContent.includes('voice-review-three'));
  assert.equal(await p.locator('#route').textContent(),voiceRoute);
  await p.locator('#sendVoice').tap();assert.match(await p.locator('#caption').textContent(),/alterado durante a revisão.*Nada enviado/);
  assert.equal(sent,beforeTyped+1);assert.equal(inferenceCount(),beforeInference);
 }finally{await other.close()}
 await p.locator('#sprite').focus();await p.keyboard.press('h');await p.locator('#panelNav a[href="#voice"]').click();await p.locator('#speakReplies').check();
 await p.locator('#settingsTalk').click();await p.keyboard.press('Escape');
 const beforeDelay=sent,beforeDelayInference=inferenceCount(),delayRequest=p.waitForRequest(r=>r.url().endsWith('/chat'));
 await postQuestion(p,'delay');await delayRequest;await p.waitForTimeout(150);
 assert.equal(inferenceCount(),beforeDelayInference+1,'resposta atrasada já está em processamento');
 await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))});
 await p.waitForTimeout(2300);
 await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'))});
 assert.equal(sent,beforeDelay+1,'ocultar cancela sem retry');assert.equal(await p.evaluate(()=>window.mockOut),null);
 assert.doesNotMatch(await p.locator('#caption').textContent(),/delay|Resposta simulada/);
 await p.locator('#sprite').focus();await p.keyboard.press('h');await p.locator('#notes').waitFor();
 await p.locator('#editTitle').click();assert.equal(await p.locator('#useLast').isVisible(),false,'resposta atrasada não restaura última conversa');
 await p.locator('#settingsTalk').click();await p.locator('#question').fill('conversa após ocultar');await p.locator('#question').press('Enter');
 await p.waitForFunction(()=>window.mockOut?.text.includes('conversa após ocultar'));
 assert.equal(sent,beforeDelay+2);assert.match(await p.locator('#caption').textContent(),/conversa após ocultar/);
 await p.locator('#stopSpeech').click();await p.locator('#sprite').focus();await p.keyboard.press('h');
 await p.locator('#useLast').waitFor();await p.locator('#useLast').click();
 assert.match(await p.locator('#noteText').inputValue(),/conversa após ocultar/);assert.doesNotMatch(await p.locator('#noteText').inputValue(),/delay/);
 await p.locator('#settingsMode').selectOption('offline');await p.locator('#settingsApply').click();
 await p.waitForFunction(()=>document.getElementById('settingsStatus').textContent.includes('Modo offline aplicado'));
 await p.close();console.log('PASS: navegação por clique/teclado em quatro tamanhos, avatar sem overflow, cancelamento limpa transcrição, reconhecimento simulado, revisão, síntese local simulada, parada, mudo, rede, permissão, aviso paisagem, destinatário fixo, 409 entre abas e cancelamento oculto sem retry.');
}

async function actionsFlow(browser,server,failures){
 const initialCalls=inferenceCount();
 for(const mobile of [false,true]){
  const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1366,height:900},isMobile:mobile,hasTouch:mobile});
  const external=[],requests=[],history=[],dialogs=[];
  let historyFailure=false,accept=true,failNavigation=false;
  const origin=`http://127.0.0.1:${server.port}`;
  await context.route('**/*',async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.origin!==origin&&url.protocol!=='file:'){
    external.push({url:request.url(),headers:request.headers()});
    if(failNavigation)return route.abort('internetdisconnected');
    return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Destino sintético</title>'});
   }
   if(request.method()==='POST'){
    const body=request.postDataJSON();requests.push({path:url.pathname,body});
    if(url.pathname==='/memory'&&body.action==='browser'){
     history.push(body);
     if(historyFailure)return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Falha sintética'})});
    }
   }
   return route.continue();
  });
  await context.addInitScript(()=>{
   window.SpeechRecognition=class{
    start(){window.actionRecognition=this;this.onstart?.()}
    abort(){this.onend?.()}
   };
  });
  const page=await context.newPage();page.setDefaultTimeout(6000);
  page.on('pageerror',error=>failures.push(error.message));
  page.on('dialog',async dialog=>{dialogs.push(dialog.message());await (accept?dialog.accept():dialog.dismiss())});
  const caption=()=>page.locator('#caption').textContent();
  const memory=body=>page.evaluate(value=>localRequest('/memory',value),body);
  let initialNotes=[],initialLogging=false;
  const submit=async text=>{
   await page.locator('#sprite').focus();await page.keyboard.press('/');
   await page.locator('#question').fill(text);await page.locator('#question').press('Enter');
  };
  const open=async(text,url)=>{
   const count=dialogs.length,before=external.length;
   const recorded=page.url().startsWith(origin)?page.waitForResponse(r=>r.url()===origin+'/memory'&&r.request().postDataJSON()?.action==='browser'):null;
   const popupEvent=page.waitForEvent('popup');await submit(text);const popup=await popupEvent;
   await popup.waitForURL(url);await popup.waitForLoadState('domcontentloaded');
   if(recorded)await recorded;
   assert.equal(dialogs.length,count+1,'uma confirmação por ação');
   assert.match(dialogs.at(-1),/este aparelho|tablet/);
   assert.equal(await popup.evaluate(()=>window.opener),null);
   assert.equal(await popup.evaluate(()=>document.referrer),'');
   if(url!=='about:blank'){
    assert.equal(external.length,before+1);
    assert.equal(external.at(-1).headers.referer,undefined);
   }
   await popup.close();await page.bringToFront();
   assert.equal(await page.locator('#question').inputValue(),'');
   assert.equal(await page.evaluate(()=>lastTurn),'');
   assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
   return dialogs.at(-1);
  };
  try{
   await page.goto(origin+'/');
   for(const text of ['crianças aprendem como?', 'ligue os pontos entre estas ideias', 'ligações entre ciência e arte']){
    assert.equal(await page.evaluate(value=>routeAction(value),text),null,text+' continua conversa');
   }
   for(const text of ['aqui abra o navegador no notebook','no notebook pesquise café neste aparelho']){
    const action=await page.evaluate(value=>routeAction(value),text);assert.match(action?.error||'',/destino|esclare|escolha/i,text);
   }
   const initial=await memory({action:'search',query:''});initialNotes=initial.items;initialLogging=initial.logging;
   await memory({action:'logging',enabled:false});
   await submit('Sagi, pesquise este assunto!');
   await page.waitForFunction(()=>document.getElementById('caption').textContent.includes('Qual assunto'));
   assert.equal(dialogs.length,0);
    assert.equal(await page.locator('#question').inputValue(),'Pesquise ');
    await submit('Pesquise este assunto.');
    assert.equal(await page.locator('#entry').isVisible(),true);
    assert.equal(await page.locator('#question').inputValue(),'Pesquise ');
    await page.locator('#question').fill('Pesquise complemento sintético');
    const clarification=page.waitForEvent('popup');await page.locator('#question').press('Enter');
    const clarified=await clarification;await clarified.waitForURL('https://duckduckgo.com/?q=complemento%20sint%C3%A9tico');await clarified.close();await page.bringToFront();
    await open('Sagi, abra o navegador aqui!','about:blank');
   assert.match(await caption(),/aba vazia/);
   await open('Abrir o navegador neste aparelho.','about:blank');
   await open('Sagi! Pesquise: ação, C++ e 日本語!','https://duckduckgo.com/?q=a%C3%A7%C3%A3o%2C%20C%2B%2B%20e%20%E6%97%A5%E6%9C%AC%E8%AA%9E!');
   const terms='ação São Tomé 日本語 + C++ & café?';
   const search='https://duckduckgo.com/?q='+encodeURIComponent(terms);
   const prompt=await open('Sagi: pesquise '+terms,search);
   assert(prompt.includes(terms));assert.match(prompt,/DuckDuckGo/);
   assert.doesNotMatch(await caption(),/São Tomé|日本語|café/);
   assert.match(await caption(),/não confirm|Não confirm/);
   await open('Sagi, abra https://example.invalid/caminho?x=ação&y=1 neste aparelho',new URL('https://example.invalid/caminho?x=ação&y=1').href);
   const beforeDialogs=dialogs.length,beforeExternal=external.length,beforePages=context.pages().length;
   for(const text of ['pesquise','Sagi, pesquise!','pesquise:','pesquise este  assunto','pesquise este assunto','Sagi, pesquise este assunto aqui.',
    'abra o navegador no tablet',
    'abra https://example.invalid no notebook','abra javascript:alert(1)','abra http://example.invalid',
    'abra https://user:password@example.invalid','abra data:text/html,oi','abra file:///tmp/sintetico',
    'abra https://example.invalid/\\evil','abra https://example.invalid/%0aX',
    'javascript:alert(1)','explique http://example.invalid','explique https://user:password@example.invalid','envie uma mensagem','apague os arquivos','Sagi, desligue o notebook']){
    await submit(text);assert.equal(dialogs.length,beforeDialogs,text);
   }
   assert.equal(context.pages().length,beforePages);assert.equal(external.length,beforeExternal);
   assert.match(await caption(),/não|Não|indisponível/);
   assert.deepEqual((await memory({action:'search',query:''})).items,initialNotes,'histórico desligado não grava ações');
   await memory({action:'logging',enabled:true});
   await open('pesquise histórico privado café','https://duckduckgo.com/?q=hist%C3%B3rico%20privado%20caf%C3%A9');
   accept=false;await submit('pesquise termo recusado');accept=true;
   assert.match(await caption(),/cancelad|recusad/);assert.equal(context.pages().length,beforePages);
   await context.setOffline(true);await submit('pesquise termo offline');
   assert.match(await caption(),/conexão|offline/);await context.setOffline(false);
   await page.waitForFunction(()=>document.getElementById('caption').textContent.includes('Conexão disponível.'));
   await page.evaluate(()=>{window.realActionOpen=window.open;window.open=()=>null});
   await submit('abra o navegador');assert.match(await caption(),/bloque|falh|Não consegui/);
   await page.evaluate(()=>{window.open=()=>{throw new Error('Falha sintética')}});
   await submit('abra o navegador');assert.match(await caption(),/falh|Não consegui/);
   await page.evaluate(()=>{window.open=window.realActionOpen});
   historyFailure=true;await open('abra o navegador','about:blank');
   await page.waitForFunction(()=>document.getElementById('memoryInfo').textContent.includes('registr'));
   historyFailure=false;
   failNavigation=true;
   const failedRequest=context.waitForEvent('requestfailed',r=>r.url()==='https://example.invalid/falha');
   const failedPopupEvent=page.waitForEvent('popup');await submit('abra https://example.invalid/falha');
   const failedPopup=await failedPopupEvent;await failedRequest;await failedPopup.close();await page.bringToFront();failNavigation=false;
   assert.match(await caption(),/Não confirmei o carregamento/);
   // Reconhecimento simulado; formulário e popup continuam reais.
   await page.locator('#sprite').focus();await page.keyboard.press('v');await page.keyboard.press('v');
   const voiceDialogs=dialogs.length,voicePages=context.pages().length;
   await page.evaluate(()=>window.actionRecognition.onresult({results:[[{transcript:'Sagi, pesquise voz revisada'}]]}));
   await page.locator('#sendVoice').waitFor();
   assert.equal(dialogs.length,voiceDialogs);assert.equal(context.pages().length,voicePages);
   await page.locator('#question').fill('pesquise voz corrigida');
   const voicePopupEvent=page.waitForEvent('popup');await page.locator('#sendVoice').click();const voicePopup=await voicePopupEvent;
   await voicePopup.waitForURL('https://duckduckgo.com/?q=voz%20corrigida');await voicePopup.close();
   await page.bringToFront();
   // User agent de tablet simulado, sem validação física.
   await page.evaluate(()=>Object.defineProperty(navigator,'userAgent',{configurable:true,value:'Mozilla/5.0 (Linux; Android 13; M8_4G) AppleWebKit/537.36 Chrome/130 Safari/537.36'}));
   await open('Sagi, abra o navegador no tablet!','about:blank');
   const saved=(await memory({action:'search',query:''})).items.filter(row=>!initialNotes.some(old=>old.id===row.id));
   assert(saved.length>=4,'histórico optativo recebe ações relatadas');
   for(const row of saved){
    assert.match(row.text,/relatado pelo navegador/);
    assert.doesNotMatch(JSON.stringify(row),/privado|café|example\.invalid|corrigida|recusado|offline/);
    await memory({action:'delete',id:row.id,revision:row.revision});
   }
   await memory({action:'logging',enabled:initialLogging});
   await page.goto(pathToFileURL(path.join(root,'index.html')).href);
   const beforeFileHistory=history.length;
   await open('Sagi, pesquise file Unicode café','https://duckduckgo.com/?q=file%20Unicode%20caf%C3%A9');
   await submit('Abra minhas notas no notebook');assert.match(await caption(),/Notebook desconectado|suporte indisponível/);
   assert.equal(history.length,beforeFileHistory,'file não usa /memory');
   assert.equal(requests.filter(r=>['/chat','/tools'].includes(r.path)).length,0,'ações nunca chegam ao modelo ou notebook');
   assert(history.some(row=>row.outcome==='opened'));assert(history.some(row=>row.outcome==='denied'));
   assert(history.some(row=>row.outcome==='offline'));assert(history.some(row=>row.outcome==='failed'));
   for(const row of history){
    assert.deepEqual(Object.keys(row).sort(),['action','outcome','tool']);
    assert.equal(row.action,'browser');assert(['browser','search','page'].includes(row.tool));
   }
  }finally{await context.close()}
 }
 assert.equal(inferenceCount(),initialCalls,'ações locais não executam inferência');
 console.log('PASS: ações locais desktop/móvel, formulário, popup isolado sem referrer, voz revisada, file, recusa/bloqueio/offline, histórico sanitizado; rede externa interceptada.');
}

async function notebookFlow(browser,failures){
 for(const mobile of [false,true]){
  const server=await startServer(0,true,true),origin=`http://127.0.0.1:${server.port}`;
  const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1366,height:900},isMobile:mobile,hasTouch:mobile});
  const requests=[],external=[],dialogs=[];
  let accept=true,stalePoll=false,staleSeen,deviceSnapshot=null;
  const controls=value=>{const file=server.controlFile+'.tmp';fs.writeFileSync(file,JSON.stringify(value),{mode:0o600});fs.renameSync(file,server.controlFile)};
  const launches=()=>fs.existsSync(server.launchLog)?fs.readFileSync(server.launchLog,'utf8').trim().split('\n').filter(Boolean).map(line=>JSON.parse(line)):[];
  await context.route('**/*',async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.origin!==origin){external.push(request.url());return route.abort()}
   if(url.pathname==='/device'&&deviceSnapshot&&(request.method()==='GET'||request.postDataJSON()?.action==='pose'))return route.fulfill({contentType:'application/json',body:JSON.stringify(deviceSnapshot)});
   if(url.pathname==='/device'&&request.method()==='GET'&&stalePoll){stalePoll=false;staleSeen();await sleep(350);return route.fulfill({contentType:'application/json',body:JSON.stringify({state:'disconnected',request_id:'pedido-antigo',tool:'editor',demo:'dispatched'})})}
   if(request.method()==='POST')requests.push({path:url.pathname,body:request.postDataJSON()});
   return route.continue();
  });
  await context.addInitScript(()=>{window.SpeechRecognition=class{start(){window.notebookRecognition=this;this.onstart?.()}abort(){this.onend?.()}}});
  const page=await context.newPage();page.setDefaultTimeout(9000);
  page.on('pageerror',error=>failures.push('notebook '+error.message));
  page.on('dialog',async dialog=>{dialogs.push(dialog.message());await (accept?dialog.accept():dialog.dismiss())});
  const el=id=>page.locator('#'+id),has=(id,text)=>page.waitForFunction(([id,text])=>document.getElementById(id).textContent.includes(text),[id,text]);
  const state=value=>page.waitForFunction(value=>document.getElementById('devices').dataset.state===value,value);
  const submit=async text=>{await el('sprite').focus();await page.keyboard.press('/');await el('question').fill(text);await el('question').press('Enter')};
  const propose=async(text,tool,query)=>{
   const count=launches().length;
   await submit(text);await el('toolConsent').waitFor();
   const body=requests.filter(row=>row.path==='/tools').at(-1).body;
   assert.deepEqual(body,tool==='search'?{action:'propose',tool,query}:{action:'propose',tool});
   assert.match(await el('toolResult').textContent(),/Destino:.*notebook/iu);
   assert.match(await el('toolResult').textContent(),/autorize também no notebook/);
   if(query)assert((await el('toolResult').textContent()).includes(query));
   assert.equal(launches().length,count,'proposta não executa aplicativo');
   assert.equal(await el('question').inputValue(),'');assert.equal(await page.evaluate(()=>lastTurn),'');
  };
  const result=async expected=>{await page.waitForFunction(value=>document.getElementById('demoState').dataset.state===value,expected);await has('toolResult',expected==='dispatched'?'Pedido encaminhado':expected==='denied'?'recusado no notebook':'Falha no notebook')};
  try{
   await page.goto(origin+'/');await submit('abrir painel');await state('disconnected');
   await page.waitForFunction(()=>!settingsRequest);
   await el('settingsMode').selectOption('groq');await el('settingsCustom').fill('fixture-notebook');await el('trialConfirmed').check();await el('settingsApply').click();await has('settingsActive','GroqCloud');
   const review=async()=>{
    await el('sprite').focus();await page.keyboard.press('v');if(!await page.evaluate(()=>!!listener))await page.keyboard.press('v');
    await page.evaluate(()=>window.notebookRecognition.onresult({results:[[{transcript:'Encontre o arquivo orçamento'}]]}));await el('sendVoice').waitFor();
    assert.match(await el('route').textContent(),/destino: este aparelho/);
    await el('question').fill('Onde está meu arquivo orçamento?');assert.match(await el('route').textContent(),/enviar a GroqCloud/);
   };
   const voiceCalls=inferenceCount(),voiceRequests=()=>requests.filter(row=>row.path==='/chat').length;
   await review();accept=false;await el('sendVoice').click();await has('caption','Envio cancelado');
   assert.match(dialogs.at(-1),/deixou de ser uma ação local.*GroqCloud/);assert.equal(voiceRequests(),0);assert.equal(inferenceCount(),voiceCalls);
   accept=true;await review();await el('question').fill('Encontre o arquivo resumo');assert.match(await el('route').textContent(),/destino: este aparelho/);
   await el('question').fill('Onde está meu arquivo orçamento?');
   const voiceSent=page.waitForRequest(request=>request.url()===origin+'/chat');await el('sendVoice').click();
   assert.match((await voiceSent).headers()['x-sagi-provider'],/GroqCloud/);await has('caption','Resposta simulada: Onde está meu arquivo orçamento?');
   assert.equal(voiceRequests(),1);assert.equal(inferenceCount(),voiceCalls+1);
   await review();const confirmedDialogs=dialogs.length;
   await page.evaluate(()=>{window.reviewBackend=activeBackend;activeBackend='Outro provedor sintético'});
   await el('question').fill('Onde está meu arquivo orçamento agora?');assert.match(await el('route').textContent(),/enviar a GroqCloud/);
   await el('sendVoice').click();await has('caption','alterado durante a revisão');assert.equal(voiceRequests(),1);assert.equal(dialogs.length,confirmedDialogs);
   await page.evaluate(()=>{activeBackend=window.reviewBackend;delete window.reviewBackend});requests.length=0;dialogs.length=0;
   const initialCalls=inferenceCount();
   for(const text of ['Sagi, abra o navegador no notebook','Pesquise termo desconectado no notebook','Abra o editor no notebook','Abra a calculadora no notebook','Abra minhas notas no notebook']){
    await submit(text);await has('toolResult','desconectado');
    assert.match(await el('toolResult').textContent(),/Não vou repetir/);assert.equal(await el('toolConsent').isVisible(),false);
   }
   assert.equal(launches().length,0);assert.equal(context.pages().length,1);
   await el('peerAddress').fill('192.168.1.8');await el('connect').click();await state('comparing');
   assert.match(await el('pairCode').textContent(),/^\d{3} \d{3} \d{3}$/);
   await el('approve').click();await state('connected');
   const localPopup=page.waitForEvent('popup');await submit('Abra o navegador');const tab=await localPopup;await tab.waitForURL('about:blank');await tab.close();await page.bringToFront();
   assert.match(dialogs.at(-1),/este aparelho/);assert.equal(launches().length,0,'destino padrão continua local com notebook conectado');
   dialogs.length=0;await submit('abrir painel');await page.waitForFunction(()=>!settingsRequest);
   const logging=page.waitForResponse(response=>response.url()===origin+'/memory'&&response.request().postDataJSON()?.action==='logging');await el('recordLog').check();await logging;
   const staleStarted=new Promise(resolve=>{staleSeen=resolve});stalePoll=true;
   await page.evaluate(()=>{pauseDevice();device()});await staleStarted;
   await propose('Abra o editor de texto no notebook','editor');await page.waitForTimeout(450);
   assert.equal(await el('toolConsent').isVisible(),true,'poll anterior não revoga nova proposta');assert.equal(await el('devices').getAttribute('data-state'),'connected');await el('denyTool').click();await has('toolResult','recusado');assert.equal(launches().length,0);
   controls({decision:'deny',launch:'success'});
   await propose('Abra a calculadora no notebook','calculator');await el('approveTool').click();await result('denied');assert.equal(launches().length,0);
   const terms='ensaio reservado São Tomé 日本語 + C++';
   for(const [text,tool,query] of [
    ['No notebook, abra o navegador','browser'],['Abra o editor no notebook','editor'],
    ['Abra a calculadora no meu notebook','calculator'],['Abra minhas notas no notebook','notes'],
    ['Pesquise '+terms+' no notebook','search',terms],['Pesquise '+'é'.repeat(160)+' no notebook','search','é'.repeat(160)],
    ['Pesquise no notebook: café','search','café'],['Pesquise no notebook café','search','café']
   ]){
    controls({decision:'allow',launch:'success',query:query||''});
    const count=launches().length;await propose(text,tool,query);
    if(tool==='notes'){
     assert.match(await el('toolResult').textContent(),/Gnote/);assert.match(await el('toolResult').textContent(),/sem selecionar ou ler/);
     assert.doesNotMatch(await el('toolResult').textContent(),/Editor de Texto/);
    }
    const allowed=page.waitForResponse(response=>response.url()===origin+'/tools'&&response.request().postDataJSON()?.action==='allow');
    await el('approveTool').click();const allowedBody=await (await allowed).json();await result('dispatched');
    const observed=page.waitForResponse(response=>response.url()===origin+'/device'&&response.request().method()==='GET');
    await page.evaluate(()=>{pauseDevice();device()});const reported=await (await observed).json();
    assert.equal(reported.request_id,allowedBody.request_id,'poll pertence ao id exato do allow');
    assert.equal(reported.demo,'dispatched');assert.equal(reported.tool,tool);
    assert.equal(launches().length,count+1);assert.equal(launches().at(-1).tool,tool);
    assert.equal(launches().at(-1).query_matches,true);assert.equal(launches().at(-1).network_thread,false);
    assert.match(await el('toolResult').textContent(),/Não confirmei/);assert.doesNotMatch(await el('toolResult').textContent(),/Abri|notas abertas|pesquisa concluída/);
    assert.equal(context.pages().length,1,'notebook nunca abre aba local');
   }
   const count=launches().length;await page.waitForTimeout(1900);assert.equal(launches().length,count,'poll não repete ação');
   for(const [tool,mode,text] of [['notes','failure','Abra minhas notas no notebook'],['editor','exception','Abra o editor no notebook']]){
    controls({decision:'allow',launch:mode});await propose(text,tool);await el('approveTool').click();await result('failed');
    assert.match(await el('toolResult').textContent(),/ausente|indisponível/);assert.match(await el('toolResult').textContent(),/nada será instalado/);
   }
   await page.evaluate(()=>{
    window.trackingTimeouts=[];window.savedSetTimeout=window.setTimeout;
    window.setTimeout=(callback,delay,...args)=>{if(delay===45000)window.trackingTimeouts.push(callback);return window.savedSetTimeout(callback,delay,...args)};
   });
   for(const mode of ['reconnect','timeout']){
    controls({decision:'hold',launch:'success'});await propose('Abra o editor no notebook','editor');await el('approveTool').click();
    await page.waitForFunction(()=>notebookRequest?.phase==='pending');
    const snapshot=await page.evaluate(async()=>{pauseDevice();return (await fetch('/device',{headers:{'X-Sagi':'1'}})).json()});
    const requestId=await page.evaluate(()=>notebookRequest.id),before=launches().length,allows=requests.filter(row=>row.path==='/tools'&&row.body.action==='allow').length;
    const poll=async data=>{deviceSnapshot=data;await page.evaluate(async()=>{pauseDevice();await device()})};
    await poll({...snapshot,state:'connected',request_id:'outro-pedido',tool:'editor',demo:'dispatched'});
    assert.equal(await page.evaluate(()=>notebookRequest.id),requestId);assert.equal(await el('demoState').getAttribute('data-state'),'pending');
    assert.doesNotMatch(await el('toolResult').textContent(),/Pedido encaminhado/);
    await poll({...snapshot,state:'connected',request_id:requestId,tool:'calculator',demo:'dispatched'});
    assert.equal(await page.evaluate(()=>notebookRequest.id),requestId);assert.equal(await el('demoState').getAttribute('data-state'),'pending');
    if(mode==='reconnect')await poll({...snapshot,state:'connected',request_id:'nova-sessao',tool:'draft',demo:'idle'});
    else{
     await page.evaluate(()=>window.trackingTimeouts[0]());assert.equal(await page.evaluate(()=>notebookRequest.id),requestId,'timeout antigo não encerra novo acompanhamento');
     await page.evaluate(()=>window.trackingTimeouts.at(-1)());
    }
    await has('toolResult','Resultado não confirmado');assert.equal(await page.evaluate(()=>notebookRequest),null);
    for(const id of ['demoState','toolResult']){
     assert.match(await el(id).textContent(),/Resultado não confirmado/);assert.match(await el(id).textContent(),/Não vou repetir/);
     assert.doesNotMatch(await el(id).textContent(),/não foi possível encaminhar|Pedido encaminhado/);
    }
    await poll({...snapshot,state:'connected',request_id:requestId,tool:'editor',demo:'dispatched'});
    assert.equal(await el('demoState').getAttribute('data-state'),'unconfirmed');assert.equal(launches().length,before);
    assert.equal(requests.filter(row=>row.path==='/tools'&&row.body.action==='allow').length,allows,'acompanhamento não reenvia autorização');
    deviceSnapshot=null;controls({decision:'deny',launch:'success'});
    await el('disconnect').click();await state('disconnected');await el('connect').click();await state('connected');
   }
   await page.evaluate(()=>{window.setTimeout=window.savedSetTimeout;delete window.savedSetTimeout;delete window.trackingTimeouts});
   controls({decision:'hold',launch:'success'});await propose('Abra o navegador no notebook','browser');
   await el('disconnect').click();await state('disconnected');await has('toolResult','Notebook desconectado');
   assert.equal(await el('toolConsent').isVisible(),false);
   const afterDisconnect=launches().length;
   await el('connect').click();await state('connected');assert.equal(launches().length,afterDisconnect);
   controls({decision:'disconnect',launch:'success'});await propose('Abra o navegador no notebook','browser');await el('approveTool').click();
   await has('toolResult','Notebook desconectado');assert.equal(launches().length,afterDisconnect);
   assert.match(await el('toolResult').textContent(),/Não vou repetir/);
   for(const id of ['demoState','toolResult']){assert.match(await el(id).textContent(),/Resultado não confirmado/);assert.doesNotMatch(await el(id).textContent(),/não foi possível encaminhar/)}
   await page.evaluate(async()=>{pauseDevice();await device()});
   assert.match(await el('demoState').textContent(),/Resultado não confirmado/);
   await el('disconnect').click();await state('disconnected');
   controls({decision:'allow',launch:'success',restart:true});await el('connect').click();await state('connected');
   await el('sprite').focus();await page.keyboard.press('v');if(!await page.evaluate(()=>!!listener))await page.keyboard.press('v');
   const beforeVoice=requests.filter(row=>row.path==='/tools').length;
   await page.evaluate(()=>window.notebookRecognition.onresult({results:[[{transcript:'Abra minhas notas no notebook'}]]}));
   await el('sendVoice').waitFor();assert.equal(requests.filter(row=>row.path==='/tools').length,beforeVoice);
   await el('question').fill('Abra a calculadora no notebook');await el('sendVoice').click();await el('toolConsent').waitFor();
   assert.deepEqual(requests.filter(row=>row.path==='/tools').at(-1).body,{action:'propose',tool:'calculator'});
   await el('approveTool').click();await result('dispatched');
   await el('toolText').fill('Abra minhas notas no notebook');await el('suggestTool').click();await el('toolConsent').waitFor();await el('denyTool').click();await has('toolResult','recusado');
   assert.equal(requests.filter(row=>row.path==='/tools'&&row.body.action==='suggest').length,0,'pedido de ação não vai ao classificador');
   for(const text of ['Aqui abra o navegador no notebook','No notebook pesquise café neste aparelho','Pesquise no notebook café aqui','Aqui pesquise no notebook: café','Pesquise no notebook','Abra https://example.invalid no notebook','Instale aplicativo no notebook','Pode ligar o notebook','Pesquise '+'a'.repeat(161)+' no notebook','Pesquise '+'😀'.repeat(81)+' no notebook']){
    const count=requests.filter(row=>row.path==='/tools').length;await submit(text);assert.equal(requests.filter(row=>row.path==='/tools').length,count);
   }
   const rows=await page.evaluate(()=>localRequest('/memory',{action:'export'}));
   assert(rows.items.some(row=>row.device==='notebook'),'histórico optativo recebe metadados do notebook');
   assert.doesNotMatch(JSON.stringify(rows),/ensaio reservado|São Tomé|日本語|C\+\+/);
   for(const file of [inferenceLog,server.launchLog,server.serviceLog])if(fs.existsSync(file))assert.doesNotMatch(fs.readFileSync(file,'utf8'),/ensaio reservado|São Tomé|日本語|C\+\+/);
   assert.equal(inferenceCount(),initialCalls,'ações não inferem mesmo com provedor ativo');
   assert.equal(requests.filter(row=>row.path==='/chat').length,0);assert.deepEqual(external,[]);assert.equal(dialogs.length,0,'consentimento notebook usa painel, sem confirmação duplicada');
   assert.equal(new Set(launches().map(row=>row.request_id)).size,launches().length,'pedido executa no máximo uma vez');
   await submit('abrir painel');await page.waitForFunction(()=>!settingsRequest);
   await el('settingsMode').selectOption('gemini');assert.match(await el('profileInfo').textContent(),/revisão humana/);
   await el('trialConfirmed').check();await el('settingsApply').click();await has('settingsActive','Gemini');
   accept=false;await submit('crianças aprendem como?');assert.match(dialogs.at(-1),/revisão humana/);assert.match(dialogs.at(-1),/Não envie dados pessoais, sensíveis/);
   assert.equal(inferenceCount(),initialCalls,'recusar aviso Gemini não infere');
   accept=true;await submit('ligue os pontos entre estas ideias');await has('caption','Resposta simulada: ligue os pontos');assert.equal(inferenceCount(),initialCalls+1,'conversa não bloqueada por prefixo');
   await submit('abrir painel');await page.waitForFunction(()=>!settingsRequest);await el('editTitle').click();await el('noteText').fill('nota sintética para revisão');await el('noteForm').locator('button.primary').click();
   await page.getByText('nota sintética para revisão',{exact:true}).waitFor();
   accept=false;await page.getByText('Usar uma vez',{exact:true}).last().click();assert.match(dialogs.at(-1),/revisão humana/);assert.match(dialogs.at(-1),/Não envie dados pessoais, sensíveis/);
   assert.equal(await page.evaluate(()=>attachment),null,'recusa não anexa nota');
   assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
  }finally{await context.close();await stopServer(server.child)}
 }
 console.log('PASS: etapa 2 desktop/móvel com TLS real, aprovação por id e launch sintético; cinco ferramentas, Gnote sem leitura, recusa nas duas telas, falha/queda sem reenvio, voz revisada, busca sem termos nos logs, sem inferência e alerta Gemini.');
}


async function localFlow(browser,server,failures){
 const origin=`http://127.0.0.1:${server.port}`,initialCalls=inferenceCount();
 const small=path.join(temporary,'pasta-sintetica'),large=path.join(temporary,'pasta-limite');
 fs.mkdirSync(path.join(small,'subpasta'),{recursive:true});fs.mkdirSync(large,{recursive:true});
 for(const name of ['reserva-privada.txt','<img onerror=alert(1)>.txt','outro.txt'])fs.writeFileSync(path.join(small,name),'CONTEUDO-NAO-LER');
 fs.writeFileSync(path.join(small,'subpasta','reserva-privada.txt'),'CONTEUDO-NAO-LER');
 for(let i=0;i<503;i++)fs.writeFileSync(path.join(large,`reserva-${String(i).padStart(3,'0')}.txt`),'CONTEUDO-NAO-LER');
 const seed=count=>{
  const result=spawnSync('python3',['-B','-c',String.raw`
import sqlite3,sys
from datetime import datetime,timedelta
with sqlite3.connect(sys.argv[1]) as db:
 db.execute('DELETE FROM notes')
 now=datetime.now()
 for i in range(int(sys.argv[2])):
  db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'decisão','você','local',?,'anotado')",(int((now-timedelta(days=1)).timestamp()),'ONTEM-SINTETICO-'+str(i)))
 db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'decisão','você','local','HOJE-NAO-MOSTRAR','anotado')",(int(now.timestamp()),))
 db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'decisão','você','local','ANTIGO-NAO-MOSTRAR','anotado')",(int((now-timedelta(days=2)).timestamp()),))
`,path.join(path.dirname(server.statePath),'memoria.sqlite3'),String(count)],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
 };
 for(const mobile of [false,true]){
  const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1366,height:900},isMobile:mobile,hasTouch:mobile});
  const requests=[],dialogs=[],external=[];let accept=true,memoryError=false,delayYesterday=false,delaySearch=false;
  await context.route('**/*',async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.origin!==origin&&url.protocol!=='file:'){external.push(request.url());return route.abort()}
   if(request.method()==='POST'){
    const body=request.postDataJSON();requests.push({path:url.pathname,body});
    if(url.pathname==='/memory'&&body.action==='search'&&delaySearch)await sleep(350);
    if(url.pathname==='/memory'&&body.action==='yesterday'){
     if(delayYesterday)await sleep(250);
     if(memoryError)return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'Falha sintética de memória'})});
    }
   }
   return route.continue();
  });
  await context.addInitScript(()=>{
   window.SpeechRecognition=class{start(){window.localRecognition=this;this.onstart?.()}abort(){this.onend?.()}};
   for(const method of ['text','arrayBuffer','stream','slice'])File.prototype[method]=()=>{throw new Error('Conteúdo não pode ser lido')};
   window.FileReader=class{constructor(){throw new Error('Conteúdo não pode ser lido')}};
   const name=Object.getOwnPropertyDescriptor(File.prototype,'name'),seen=new WeakSet();
   window.examinedNames=0;
   Object.defineProperty(File.prototype,'name',{get(){if(!seen.has(this)){seen.add(this);window.examinedNames++}return name.get.call(this)}});
  });
  const page=await context.newPage();page.setDefaultTimeout(6000);page.on('pageerror',error=>failures.push(error.message));
  page.on('dialog',async dialog=>{dialogs.push(dialog.message());await(accept?dialog.accept():dialog.dismiss())});
  const el=id=>page.locator('#'+id),has=(id,text)=>page.waitForFunction(([id,text])=>document.getElementById(id).textContent.includes(text),[id,text]);
  const submit=async text=>{await el('sprite').focus();await page.keyboard.press('/');await el('question').fill(text);await el('question').press('Enter')};
  const choose=async(text,directory)=>{
   const count=dialogs.length;await page.evaluate(()=>window.examinedNames=0);
   const pending=page.waitForEvent('filechooser');if(text)await submit(text);else await el('findFile').locator('button').click();const chooser=await pending;
   assert.equal(await chooser.element().getAttribute('webkitdirectory'),'');
   await chooser.setFiles(directory);await has('fileInfo','examinad');
   assert.equal(dialogs.length,count+1,'uma confirmação por escolha de pasta');
   assert.equal(await chooser.element().evaluate(input=>input.files.length),0,'limpa FileList');
   assert(await page.evaluate(()=>window.examinedNames<=500),'examina no máximo 500 nomes');
   assert.equal(await page.locator('input[type=file]').count(),0,'limpa input e FileList após busca');
   assert.equal(await el('fileQuery').inputValue(),'');
  };
  try{
   await page.goto(origin+'/');memoryError=true;await submit('O que fizemos ontem?');await has('memoryInfo','Não consegui consultar');
   assert(await el('memoryFilter').isVisible());assert(await el('normalMemory').isVisible());
   memoryError=false;await el('normalMemory').click();await el('notes').waitFor();
   await page.waitForFunction(()=>!notesBusy&&!settingsRequest);
   await page.evaluate(()=>localRequest('/memory',{action:'logging',enabled:true}));
   seed(0);
   await page.evaluate(()=>{
    const previous=notebookRequest;notebookRequest={id:'pedido-exato',tool:'editor',phase:'sending'};
    $('toolResult').textContent='Aguardando pedido exato';
    updateNotebook({state:'connected',request_id:'pedido-antigo',tool:'editor',demo:'dispatched'});
    updateNotebook({state:'connected',request_id:'sessao-antiga',tool:'draft',demo:'idle'});
    if($('toolResult').textContent!=='Aguardando pedido exato')throw new Error('Poll anterior alterou envio');
    notebookRequest.phase='pending';
    for(const id of ['pedido-antigo','outro-pedido'])updateNotebook({state:'connected',request_id:id,tool:'editor',demo:'dispatched'});
    if($('toolResult').textContent!=='Aguardando pedido exato'||notebookRequest.id!=='pedido-exato')throw new Error('Resultado de outro pedido atribuído');
    updateNotebook({state:'connected',request_id:'pedido-exato',tool:'editor',demo:'dispatched'});
    if(notebookRequest!==null||!$('toolResult').textContent.includes('Pedido encaminhado'))throw new Error('Resultado exato ignorado');
    if(Object.values(notebookTools).some(label=>label.includes('.desktop')))throw new Error('ID técnico no rótulo diário');
    for(const phase of ['proposing','proposed','sending','pending']){
     notebookRequest={id:'pedido-exato',tool:'editor',phase};activeTicket='ticket-sintetico';$('toolConsent').hidden=false;
     updateNotebook({state:'disconnected',request_id:'pedido-antigo',tool:'editor',demo:'dispatched'});
     if(notebookRequest!==null||activeTicket||!$('toolConsent').hidden||!$('toolResult').textContent.includes('Notebook desconectado'))throw new Error('Desconexão preservou aprovação em '+phase);
    }
    notebookRequest=previous;
   });
   for(const [text,destination,query] of [
    ['pesquise como escrever no notebook usando Linux','local','como escrever no notebook usando Linux'],
    ['Pesquise no notebook: café','notebook','café'],['pesquise no notebook café','notebook','café'],
    ['No notebook, pesquise café','notebook','café'],['Pesquise café no notebook','notebook','café'],
    ['Sagi, por favor pesquise no meu computador: café por favor','notebook','café'],
    ['Pesquise aqui: café','local','café'],['Pesquise no tablet café','tablet','café'],
    ['No notebook pesquise no notebook: café','notebook','café']
   ]){
    const action=await page.evaluate(text=>routeAction(text),text);assert.equal(action.destination,destination,text);assert.equal(action.query,query,text);assert.equal(action.error,undefined,text);
   }
   for(const text of ['Pesquise no notebook café aqui','Aqui pesquise no notebook: café','No notebook pesquise no tablet café'])assert.match((await page.evaluate(text=>routeAction(text),text)).error,/conflitantes/);
   for(const text of ['Aqui abra o navegador no notebook','No notebook pesquise café neste aparelho'])assert.match((await page.evaluate(text=>routeAction(text),text)).error,/conflitantes/);
   await page.evaluate(()=>{window.seenNotes=[];new MutationObserver(()=>window.seenNotes.push(document.getElementById('noteList').textContent)).observe(document.getElementById('noteList'),{childList:true,subtree:true})});
   requests.length=0;await submit('O que fizemos ontem?');await has('memoryInfo','Nenhum registro de ontem');
   assert.equal(await el('lab').getAttribute('aria-hidden'),'false');assert.match(await el('memoryFilter').textContent(),/ontem/i);
   assert.equal(await el('noteList').locator('article').count(),0);
   assert.deepEqual(requests.filter(row=>row.path==='/memory').map(row=>row.body),[{action:'yesterday'}]);
   seed(35);delaySearch=true;
   const oldSearch=page.waitForRequest(request=>request.url()===origin+'/memory'&&request.postDataJSON()?.action==='search');
   await page.evaluate(()=>{memoryAction({action:'search',query:''})});await oldSearch;
   delayYesterday=true;await submit('voltar');requests.length=0;
   await submit('O que fizemos ontem?');assert.equal(await el('noteList').locator('article').count(),0);
   await has('noteList','ONTEM-SINTETICO');assert.equal(await el('noteList').locator('article').count(),30);delayYesterday=false;delaySearch=false;await page.waitForTimeout(400);
   assert.deepEqual(requests.filter(row=>row.path==='/memory').map(row=>row.body),[{action:'yesterday'}]);
   assert.doesNotMatch((await page.evaluate(()=>window.seenNotes)).join(' '),/HOJE-NAO-MOSTRAR|ANTIGO-NAO-MOSTRAR/);
   memoryError=true;await submit('O que fizemos ontem?');await has('memoryInfo','Não consegui consultar');
   assert.equal(await el('noteList').locator('article').count(),0);memoryError=false;
   await el('normalMemory').click();await has('noteList','HOJE-NAO-MOSTRAR');assert.match(await el('memoryFilter').textContent(),/Busca normal/);
   await el('searchNotes').fill('ANTIGO-NAO-MOSTRAR');await el('searchNotes').press('Enter');await has('noteList','ANTIGO-NAO-MOSTRAR');
   assert.equal(await el('noteList').locator('article').count(),1);
   delaySearch=true;const pendingNotes=page.waitForRequest(request=>request.url()===origin+'/memory'&&request.postDataJSON()?.action==='search');
   await page.evaluate(()=>{memoryAction()});await pendingNotes;
   const before=dialogs.length;await submit('Encontre aquele arquivo.');await has('fileInfo','parte do nome');assert.equal(dialogs.length,before);
   delaySearch=false;await page.waitForTimeout(400);assert.equal(await el('noteList').textContent(),'');assert.equal(await el('notes').isVisible(),false,'busca de arquivo limpa notas antigas e invalida leitura pendente');
   await el('fileQuery').fill('reserva');await choose(null,small);assert.equal(await el('fileResults').locator('li').count(),2);
   assert.match(dialogs.at(-1),/subpastas/);assert.match(dialogs.at(-1),/pastas pequenas/);assert.match(dialogs.at(-1),/sem enviar|não serão enviados/i);
   assert.match(await el('fileInfo').textContent(),/apenas local/i);assert.match(await el('fileInfo').textContent(),/4 entradas/);
   assert.deepEqual((await el('fileResults').locator('li').allTextContents()).sort(),['pasta-sintetica/reserva-privada.txt','pasta-sintetica/subpasta/reserva-privada.txt']);
   await choose('procure arquivo <img',small);assert.equal(await el('fileResults').locator('img').count(),0);assert.match(await el('fileResults').textContent(),/<img onerror=alert\(1\)>/);
   const visibility=async hidden=>page.evaluate(hidden=>{Object.defineProperty(document,'hidden',{configurable:true,value:hidden});document.dispatchEvent(new Event('visibilitychange'))},hidden);
   for(const selectionWhileHidden of [true,false]){
    await page.locator('#panelNav a[href="#memory"]').click();await has('noteList','ANTIGO-NAO-MOSTRAR');
    const reads=()=>requests.filter(row=>row.path==='/memory'&&['search','yesterday'].includes(row.body.action)).length;
    const readsBefore=reads();await page.evaluate(()=>window.seenNotes=[]);
    const pending=page.waitForEvent('filechooser');await submit('Encontre o arquivo reserva');const native=await pending;
    await visibility(true);assert.equal(await page.locator('input[type=file]').count(),1,'seletor Android não cancela ao ocultar');
    assert.equal(await el('fileResults').textContent(),'');assert.equal(await el('fileQuery').inputValue(),'');
    if(selectionWhileHidden){await native.setFiles(small);assert.equal(await el('fileResults').textContent(),'');assert.equal(await page.evaluate(()=>typeof fileResume),'function')}
    await visibility(false);if(!selectionWhileHidden)await native.setFiles(small);
    await has('fileInfo','examinad');assert.equal(await el('fileResults').locator('li').count(),2);
    assert.equal(await native.element().evaluate(input=>input.files.length),0);assert.equal(await page.locator('input[type=file]').count(),0);
    assert.equal(await page.evaluate(()=>fileResume),null);
    await page.waitForTimeout(400);assert.equal(reads(),readsBefore,'retorno do seletor não consulta memória');
    assert.equal(await el('noteList').textContent(),'');assert.equal(await el('notes').isVisible(),false);
    assert.doesNotMatch((await page.evaluate(()=>window.seenNotes)).join(' '),/ONTEM-SINTETICO|HOJE-NAO-MOSTRAR|ANTIGO-NAO-MOSTRAR/);
   }
   await page.locator('#panelNav a[href="#memory"]').click();await has('noteList','ANTIGO-NAO-MOSTRAR');
   for(const close of ['panel','pagehide']){
    const pending=page.waitForEvent('filechooser');await submit('Encontre o arquivo reserva');const stale=await pending;
    await visibility(true);await stale.setFiles(small);
    await page.evaluate(close=>{window.staleInput=filePicker;if(close==='panel')scene(false);else window.dispatchEvent(new Event('pagehide'))},close);
    await visibility(false);
    await page.evaluate(()=>{window.staleInput.dispatchEvent(new Event('change'));window.staleInput.dispatchEvent(new Event('cancel'));window.staleInput=null});
    assert.equal(await el('fileResults').textContent(),'');assert.equal(await el('fileQuery').inputValue(),'');
    assert.equal(await stale.element().evaluate(input=>input.files.length),0);assert.equal(await page.locator('input[type=file]').count(),0);
    assert.equal(await page.evaluate(()=>fileResume),null);
   }
   await choose('Encontre o arquivo inexistente',small);assert.match(await el('fileInfo').textContent(),/Nenhum nome/);
   await choose('Encontre o arquivo reserva',large);assert.equal(await el('fileResults').locator('li').count(),5);assert.match(await el('fileInfo').textContent(),/parcial/i);assert.match(await el('fileInfo').textContent(),/500 entradas/);
   accept=false;await submit('Encontre o arquivo recusa');await has('fileInfo','recusada');accept=true;
   const cancelled=page.waitForEvent('filechooser');await submit('Encontre o arquivo cancelar');const chooser=await cancelled;await (await chooser.element()).evaluate(input=>input.dispatchEvent(new Event('cancel')));await has('fileInfo','cancelada');
   await page.evaluate(()=>{window.directoryDescriptor=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'webkitdirectory');delete HTMLInputElement.prototype.webkitdirectory});
   await submit('procure arquivo indisponivel');await has('fileInfo','indisponível');
   await page.evaluate(()=>Object.defineProperty(HTMLInputElement.prototype,'webkitdirectory',window.directoryDescriptor));
   await page.evaluate(()=>{window.savedFileClick=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){if(this.type==='file')throw new Error('Seletor bloqueado');return window.savedFileClick.call(this)}});
   await submit('procure arquivo falha');await has('fileInfo','Não consegui abrir');await page.evaluate(()=>HTMLInputElement.prototype.click=window.savedFileClick);
   const remoteBefore=requests.length,dialogBefore=dialogs.length;
   for(const text of ['Encontre o arquivo reserva no notebook','Encontre aquele arquivo no notebook','O que fizemos ontem no notebook?','Encontre o arquivo reserva na nuvem'])await submit(text);
   assert.equal(dialogs.length,dialogBefore);assert.equal(requests.slice(remoteBefore).filter(row=>['/tools','/chat','/memory'].includes(row.path)).length,0,'pedido remoto não vira local ou modelo');
   await context.setOffline(true);await choose('procure arquivo reserva',small);await context.setOffline(false);
   await el('sprite').focus();await page.keyboard.press('v');await page.keyboard.press('v');
   const voiceBefore=dialogs.length;await page.evaluate(()=>window.localRecognition.onresult({results:[[{transcript:'Encontre o arquivo reserva'}]]}));await el('sendVoice').waitFor();assert.equal(dialogs.length,voiceBefore);
   await el('question').fill('Encontre aquele arquivo');await el('sendVoice').click();await has('fileInfo','parte do nome');
   await submit('voltar');assert.equal(await el('fileResults').textContent(),'');
   await page.waitForTimeout(150);
   const records=await page.evaluate(()=>localRequest('/memory',{action:'export'}));
   assert(records.items.some(row=>row.text.includes('Busca em arquivos locais')));
   assert.doesNotMatch(JSON.stringify(requests)+JSON.stringify(records),/reserva-privada|reserva-subpasta|CONTEUDO-NAO-LER|onerror=alert|pasta-sintetica|inexistente|cancelar|indisponivel/);
   assert.equal(requests.filter(row=>row.path==='/chat'||row.path==='/tools').length,0);assert.deepEqual(external,[]);
   assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
   await page.goto(pathToFileURL(path.join(root,'index.html')).href);await submit('O que fizemos ontem?');await has('memoryInfo','--estado-local');assert.equal(await el('lab').getAttribute('aria-hidden'),'false');
   await choose('procure arquivo reserva',small);
   assert(await el('lab').evaluate(node=>node.scrollWidth<=node.clientWidth));
  }finally{await context.close()}
 }
 const withoutState=await startServer(0,true,false,false);
 try{
  const page=await browser.newPage();const calls=[];
  page.on('request',request=>{if(request.method()==='POST')calls.push(new URL(request.url()).pathname)});
  await page.goto(`http://127.0.0.1:${withoutState.port}/`);
  await postQuestion(page,'O que fizemos ontem?');
  assert.match(await page.locator('#memoryInfo').textContent(),/--estado-local/);
  assert.equal(await page.locator('#lab').getAttribute('aria-hidden'),'false');
  assert(!calls.some(path=>['/memory','/chat','/tools'].includes(path)));
  await page.close();
 }finally{await stopServer(withoutState.child)}
 assert.equal(inferenceCount(),initialCalls,'ações locais não usam inferência');
 console.log('PASS: local-only desktop/móvel Chromium; SQLite ontem vazio/30, filtro sem flash, erro, pasta real setFiles(directory), limites 5/500, recusa/cancelamento/indisponibilidade, voz revisada, sem conteúdo/upload/inferência.');
}
