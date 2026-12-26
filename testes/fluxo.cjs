// Executa o código da página com relógio, eventos e reconhecedor simulados.
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const src=html.split('<script>')[1].split('</script>')[0];
const nodes={},events={}, timers=new Map();
let frame,id=0, t=1200, active=false, started=0, hiddenCancels=0, motionChange;
function el(name){
 const data={}, own={};
 return {data,children:[],open:false,value:'',checked:false,
 dataset:{},getAttribute(k){return data[k]??null},
 get textContent(){return data.text||''},
 set textContent(v){data.text=String(v);this.children=[]},
 hidden:name==="entry",focus(){},blur(){},style:{},classList:{toggle(key,b){data[key]=b}},
 setAttribute(k,v){data[k]=String(v)},addEventListener(k,f){own[k]=f;events[k]=f},dispatch(k,e={}){return own[k]?.(e)},
 appendChild(child){this.children.push(child)},setPointerCapture(){},contains(o){return o===this},
 getBoundingClientRect(){return {width:700,height:700,top:0,left:0}}};
}
for(const [,key] of html.matchAll(/ id="([^"]+)"/g)){
 assert(!nodes[key],key);nodes[key]=el(key)
}
const document=Object.assign(el(),{body:el(),getElementById:k=>nodes[k],createElement:el});
class Speech{
 start(){active=this;started++;this.onstart()}
 abort(){active=false;this.onend()}
}
function step(ms){
 t+=ms;
 for(const [key,job] of [...timers]) if(job.until<=t&&timers.delete(key))job.fn();
 frame(t);
}
const fixedMath=Object.create(Math);fixedMath.random=()=>.5;
const ctx={Math:fixedMath,window:{SpeechRecognition:Speech,addEventListener(){}},navigator:{onLine:true},document,performance:{now:()=>t},innerWidth:800,innerHeight:1280,
 matchMedia:()=>({matches:false,addEventListener(type,fn){motionChange=fn}}),requestAnimationFrame:f=>{frame=f;return ++id},cancelAnimationFrame(){hiddenCancels++},setInterval(){return ++id},clearInterval(){},AbortController,
 setTimeout(fn,dt){timers.set(++id,{fn,until:t+dt});return id},clearTimeout:key=>timers.delete(key)};
vm.runInNewContext(src+"\nglobalThis.testAvatar={state:deriveAvatarState,set(v){sleeping=!!v.sleep;listener=v.listening?{}:null;busy=!!v.thinking;avatarEvent=v.disconnected?'disconnected':'idle';talking=v.responding?performance.now()+1000:0;joy=v.happy?performance.now()+1000:0;curious=v.curious?performance.now()+1000:0;surpriseUntil=v.surprised?performance.now()+500:0},render:animate,aim,resetSleep,sleepTimer:()=>sleepTimer,sleeping:()=>sleeping};",ctx);
const lab=()=>!!document.body.data.lab;
ctx.testAvatar.set({});assert.equal(ctx.testAvatar.state(),'idle');
ctx.testAvatar.set({happy:true});assert.equal(ctx.testAvatar.state(),'happy');
ctx.testAvatar.set({responding:true});assert.equal(ctx.testAvatar.state(),'responding');
ctx.testAvatar.set({curious:true});assert.equal(ctx.testAvatar.state(),'curious');
ctx.testAvatar.set({surprised:true});assert.equal(ctx.testAvatar.state(),'surprised');
ctx.testAvatar.set({sleep:true});assert.equal(ctx.testAvatar.state(),'sleep');
ctx.testAvatar.set({disconnected:true});assert.equal(ctx.testAvatar.state(),'disconnected');
ctx.testAvatar.set({sleep:true,disconnected:true});assert.equal(ctx.testAvatar.state(),'sleep');
ctx.testAvatar.set({sleep:true,listening:true,disconnected:true});assert.equal(ctx.testAvatar.state(),'listening');
ctx.testAvatar.set({thinking:true,sleep:true});assert.equal(ctx.testAvatar.state(),'thinking');
ctx.testAvatar.set({disconnected:true});assert.equal(ctx.testAvatar.state(),'disconnected');
ctx.testAvatar.set({});ctx.testAvatar.aim(350,350);assert.equal(ctx.testAvatar.state(),'curious','toque/ponteiro deve provocar curiosidade');
ctx.testAvatar.set({listening:true});ctx.testAvatar.aim(350,350);assert.equal(ctx.testAvatar.state(),'listening','escuta bloqueia curiosidade');
ctx.testAvatar.set({thinking:true});ctx.testAvatar.aim(350,350);assert.equal(ctx.testAvatar.state(),'thinking','pensamento bloqueia curiosidade');
ctx.testAvatar.set({disconnected:true});ctx.testAvatar.aim(350,350);assert.equal(ctx.testAvatar.state(),'disconnected','desconexão continua prioritária');
document.hidden=true;assert.equal(ctx.testAvatar.state(),'hidden');document.hidden=false;
ctx.testAvatar.set({});
motionChange({matches:true});t+=120;ctx.testAvatar.render(t);
const staticPose=['head','fringe','torso','star','orbit','pin','wingL','wingR','mouth'].map(key=>nodes[key].data.transform);
t+=500;ctx.testAvatar.render(t);
assert.deepEqual(['head','fringe','torso','star','orbit','pin','wingL','wingR','mouth'].map(key=>nodes[key].data.transform),staticPose,'reduced motion deve manter pose decorativa estática');
motionChange({matches:false});
const pt=y=>({isPrimary:true,button:0,clientX:360,clientY:y,pointerId:1,target:nodes.sprite});
function touch(d=100,y=400){events.pointerdown(pt(400));step(d);events.pointerup(pt(y))}
function speak(s){active.onresult({results:[[{transcript:s}]]})}
step(44);assert.equal(lab(),false);
assert.equal(started,0);
touch(100,250);assert(lab());assert.equal(nodes.resolution.textContent,'800 × 1280');
touch();assert(!lab());assert(ctx.testAvatar.sleepTimer(),'tap deve reagendar sono');
const tapSleep=[...timers.values()].find(job=>job.until===t+120000);assert(tapSleep,'tap deve armar timer de 120 s');
tapSleep.fn();assert(ctx.testAvatar.sleeping(),'timer de 120 s deve adormecer');ctx.testAvatar.set({});ctx.testAvatar.resetSleep();
touch(700);assert(!active);assert.match(nodes.caption.textContent,/servidor/);
touch(700);assert(active);assert.equal(active.lang,'pt-BR');
speak('Sagi, abre o home lab');assert(!active);assert(lab());
touch(700);speak('Sagi, volta!');assert(!active);assert(!lab());
touch(700);speak('Abra o painel');assert(lab());
touch(700);speak('Fecha o homelab');assert(!lab());
touch(700);speak('Abra os meus arquivos');assert(!lab());assert.match(nodes.caption.textContent,/Tente/);
touch(700);active.onerror();assert(!active);
touch(700);step(13000);assert(!active);
touch(700);document.hidden=true;events.visibilitychange();assert(!active);assert(hiddenCancels>0);
document.hidden=false;events.visibilitychange();
events.keydown({key:'h'});assert(lab());
events.keydown({key:'Escape'});assert(!lab());
touch(700);speak('Dorme');step(400);
assert.equal(nodes.rest.data.opacity,'1');
assert.equal(nodes.shutL.data.opacity,'1');
touch();step(800);step(6400);step(140);assert.equal(nodes.openL.data.opacity,'1');
for(const n of Object.values(nodes))assert(!String(n.data.transform).includes('NaN'));
ctx.window={};document.body=el();
vm.runInNewContext(src,{...ctx});touch(750);assert.match(nodes.caption.textContent,/indisponível/);
touch(160,250);assert(lab());assert.equal(nodes.voiceStatus.textContent,'Sem suporte');
console.log('OK · gestos, consentimento, comandos, falhas, sono, teclado e modo sem voz');

// Caminho de texto ao abrir a página entregue pela ponte no tablet.
let sent=[];
const net={...ctx,fetch:async (url,params)=>{
  sent.push([url,JSON.parse(params.body)]);
  return {ok:true,json:async()=>({answer:'Quatro!'})};
}};
document.body=el();
vm.runInNewContext(src.replace("const backend='';","const backend='Ollama';")+"\nglobalThis.testAvatar={sleepTimer:()=>sleepTimer,sleeping:()=>sleeping};",net);
events.pointerdown(pt(450));
events.pointerup({...pt(450),clientX:180});
assert.equal(nodes.entry.hidden,false);
nodes.question.value='Sagi, quanto é dois mais dois?';
events.submit({preventDefault(){}});
assert.deepEqual(sent,[['/chat',{text:'Sagi, quanto é dois mais dois?'}]]);
setImmediate(()=>{
 assert.equal(nodes.caption.textContent,'Quatro!');
 assert.equal(nodes.entry.hidden,true);
 const responseSleep=timers.get(net.testAvatar.sleepTimer());assert(responseSleep,'fim da pergunta deve reagendar sono');assert.equal(responseSleep.until,t+120000);
 responseSleep.fn();assert(net.testAvatar.sleeping(),'timer após resposta deve adormecer');
 console.log('OK · texto digitado, envio ao servidor, resposta e timer de sono');
 metricFlow().then(providerFlow).then(settingsFlow).catch(error=>{console.error(error);process.exitCode=1});
});

async function metricFlow(){
 const pending=[];
 document.body=el();
 const label='Página servida localmente · inicializações: 2';
 const local=src.replace('monitoring=false','monitoring=true')
  .replace("const backend='';","const backend='Local · sem modelo';")
  .replace('Página servida localmente',label);
 vm.runInNewContext(local,{...ctx,fetch:(url,options)=>new Promise(resolve=>pending.push({url,options,resolve}))});
 assert.equal(pending.length,0);
 events.keydown({key:'h'});
 assert.equal(pending.length,1);
 assert.equal(pending[0].url,'/metrics');
 const sample={at:1700000000,start:2,uptime_s:90,cpu_s:3,rss_kib:2048,battery_pct:59,temp_c:31,status:'charging'};
 const success={ok:true,json:async()=>({...sample,history_ok:true,samples:Array(14).fill(sample)})};
 const flush=()=>new Promise(resolve=>setImmediate(resolve));
 pending[0].resolve(success);await flush();
 assert.match(nodes.battery.textContent,/59%.*carregando/);
 assert.equal(nodes.server.textContent,label);
 assert.equal(nodes.history.children.length,0);
 events.keydown({key:'Enter',target:nodes.metricsSummary,preventDefault(){assert.fail('Enter deve abrir o histórico')}});
 assert(lab());
 nodes.metricsDetails.open=true;events.toggle();
 assert.equal(nodes.history.children.length,12);
 assert.match(nodes.history.children[0].textContent,/59%/);
 const visibility=hidden=>{document.hidden=hidden;events.visibilitychange()};
 visibility(true);visibility(false);
 pending[1].resolve({ok:false});await flush();
 assert.equal(nodes.history.children.length,0);
 assert.equal(nodes.server.textContent,'Indisponível');
 visibility(true);visibility(false);
 pending[2].resolve(success);await flush();
 assert.equal(nodes.server.textContent,label);
 visibility(true);visibility(false);
 events.keydown({key:'Escape'});
 assert(pending[3].options.signal.aborted);
 console.log('OK · métricas, histórico, teclado, falha, recuperação e cancelamento');
}

async function providerFlow(){
 const pending=[],flush=()=>new Promise(resolve=>setImmediate(resolve));
 document.body=el();
 const appSrc=src.replace("const backend='';","const backend='NVIDIA';")+"\nglobalThis.testApp={command,state:deriveAvatarState};";
 const appCtx={...ctx,fetch:(url,options)=>new Promise((resolve,reject)=>{pending.push({url,options,resolve});options.signal.addEventListener('abort',()=>reject(new Error('aborted')))} )};
 vm.runInNewContext(appSrc,appCtx);
 appCtx.testApp.command('abre painel');
 assert.equal(pending.length,0,'comando local não pode chamar modelo');
 appCtx.testApp.command('responda isto');
 assert.equal(pending.length,1);
 assert.equal(pending[0].options.signal.aborted,false);
 assert([...timers.values()].some(job=>job.until===t+35000),'NVIDIA timeout deve ser 35 s');
 pending[0].resolve({ok:false,status:503,json:async()=>({error:'Limite NVIDIA: tente mais tarde'})});await flush();
 assert.match(nodes.caption.textContent,/Limite NVIDIA/);
 assert.equal(appCtx.testApp.state(),'disconnected');
 appCtx.testApp.command('responda outra vez');
 assert.equal(pending.length,2);
 pending[1].resolve({ok:false,status:403,json:async()=>({error:'Forbidden'})});await flush();
 assert.match(nodes.caption.textContent,/recarregue a página/);
 appCtx.testApp.command('cancelar este pedido');
 assert.equal(pending.length,3);
 events.keydown({key:'Escape'});
 assert.equal(pending[2].options.signal.aborted,true);
 assert.match(nodes.caption.textContent,/pode ainda processá-lo/);
 console.log('OK · NVIDIA, comandos locais, desconexão, sessão 403 e cancelamento');
}

async function settingsFlow(){
 const pending=[],flush=()=>new Promise(resolve=>setImmediate(resolve));
 document.body=el();
 const appSrc=src.replace("const settingsEnabled=false; // SAGI_SETTINGS","const settingsEnabled=true;")+"\nglobalThis.testSettings={active:()=>activeBackend,command};";
 const appCtx={...ctx,fetch:(url,options)=>new Promise(resolve=>pending.push({url,options,resolve}))};
 vm.runInNewContext(appSrc,appCtx);
 events.keydown({key:'h'});
 assert.equal(pending.length,1,'abrir painel deve carregar settings uma vez');
 assert.equal(pending[0].url,'/settings');
 assert.equal(pending[0].options.headers['X-Sagi'],'1');
 pending[0].resolve({ok:true,json:async()=>({mode:'offline',model:null,label:'Offline · sem modelo',nvidia:{key_configured:false,models:[{id:'nvidia/nemotron-3.5-lightning-30b-a3b',name:'Lightning'}]}})});await flush();
 assert.match(nodes.provider.textContent,/Offline/);
 assert.match(nodes.settingsKey.textContent,/ausente/);
 assert.equal(nodes.settingsModel.value,'nvidia/nemotron-3.5-lightning-30b-a3b','offline GET deve preparar primeiro modelo válido');
 assert.equal(nodes.settingsModel.children[0].value,'nvidia/nemotron-3.5-lightning-30b-a3b','opções devem vir do GET');
 const keyEvent={key:'h',stopPropagation(){this.stopped=true}};nodes.settings.dispatch('keydown',keyEvent);assert(keyEvent.stopped,'teclado do formulário deve parar propagação antes dos atalhos globais');
 nodes.settingsMode.value='nvidia';nodes.settingsMode.dispatch('change');
 assert.equal(nodes.trialConfirmed.checked,false,'trocar modo deve limpar confirmação');
 nodes.settingsModel.value='nvidia/nemotron-3.5-lightning-30b-a3b';
 nodes.trialConfirmed.checked=true;
 nodes.settingsForm.dispatch('submit',{preventDefault(){}});
 assert.equal(pending[1].url,'/settings');
 assert.equal(pending[1].options.headers['X-Sagi-Provider'],'Offline · sem modelo');
 assert.deepEqual(JSON.parse(pending[1].options.body),{mode:'nvidia',model:'nvidia/nemotron-3.5-lightning-30b-a3b',trial_confirmed:true});
 pending[1].resolve({ok:false,status:503,json:async()=>({error:'Chave privada indisponível'})});await flush();
 assert.equal(appCtx.testSettings.active(),'Offline · sem modelo','erro não troca provedor ativo');
 assert.match(nodes.settingsStatus.textContent,/privada/);
 nodes.settingsMode.value='nvidia';nodes.settingsMode.dispatch('change');
 nodes.settingsModel.value='custom';nodes.settingsModel.dispatch('change');nodes.settingsCustom.value='nvidia/model:bad';nodes.trialConfirmed.checked=true;
 nodes.settingsForm.dispatch('submit',{preventDefault(){}});
 assert.equal(pending.length,2,'ID com dois-pontos deve ser recusado antes do POST');
 assert.match(nodes.settingsStatus.textContent,/ID NVIDIA válido/);
 nodes.settingsCustom.value='nvidia/custom-model';nodes.settingsCustom.dispatch('input',{});
 assert.equal(nodes.trialConfirmed.checked,false,'editar ID deve limpar confirmação');
 nodes.trialConfirmed.checked=true;nodes.settingsForm.dispatch('submit',{preventDefault(){}});
 assert.deepEqual(JSON.parse(pending[2].options.body),{mode:'nvidia',model:'nvidia/custom-model',trial_confirmed:true});
 pending[2].resolve({ok:true,status:200,json:async()=>({mode:'nvidia',model:'nvidia/custom-model',label:'NVIDIA · custom-model',nvidia:{key_configured:true,models:[]}})});await flush();
 assert.equal(appCtx.testSettings.active(),'NVIDIA · custom-model');
 appCtx.testSettings.command('pergunta pós-troca');
 assert.equal(pending[3].url,'/chat');
 assert.equal(pending[3].options.headers['X-Sagi-Provider'],'NVIDIA · custom-model');
 pending[3].resolve({ok:true,json:async()=>({answer:'ok'})});await flush();
 nodes.settingsMode.value='offline';nodes.settingsMode.dispatch('change');
 assert.equal(nodes.trialConfirmed.checked,false);
 console.log('OK · settings, modelo padrão, reset, ID estrito, troca confirmada e chat atualizado');
}
