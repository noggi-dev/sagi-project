// Executa o código da página com relógio, eventos e reconhecedor simulados.
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const src=html.split('<script>')[1].split('</script>')[0];
const nodes={},events={}, timers=new Map();
let frame,id=0, t=1200, active=false, started=0;
function el(name){
 const data={};
 return {data,hidden:name==="entry",focus(){},blur(){},style:{},classList:{toggle(key,b){data[key]=b}},
 setAttribute(k,v){data[k]=String(v)},addEventListener(k,f){events[k]=f},
 appendChild(){},setPointerCapture(){},contains(o){return o===this},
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
const ctx={window:{SpeechRecognition:Speech},document,performance:{now:()=>t},innerWidth:800,innerHeight:1280,
 matchMedia:()=>({matches:false}),requestAnimationFrame:f=>frame=f,setInterval(){},
 setTimeout(fn,dt){timers.set(++id,{fn,until:t+dt});return id},clearTimeout:key=>timers.delete(key)};
vm.runInNewContext(src,ctx);
const lab=()=>!!document.body.data.lab;
const pt=y=>({isPrimary:true,button:0,clientX:360,clientY:y,pointerId:1,target:nodes.sprite});
function touch(d=100,y=400){events.pointerdown(pt(400));step(d);events.pointerup(pt(y))}
function speak(s){active.onresult({results:[[{transcript:s}]]})}
step(44);assert.equal(lab(),false);
assert.equal(started,0);
touch(100,250);assert(lab());assert.equal(nodes.resolution.textContent,'800 × 1280');
touch();assert(!lab());
touch(700);assert(!active);assert.match(nodes.caption.textContent,/servidor/);
touch(700);assert(active);assert.equal(active.lang,'pt-BR');
speak('Sagi, abre o home lab');assert(!active);assert(lab());
touch(700);speak('Sagi, volta!');assert(!lab());
touch(700);speak('Abra o painel');assert(lab());
touch(700);speak('Fecha o homelab');assert(!lab());
touch(700);speak('Abra os meus arquivos');assert(!lab());assert.match(nodes.caption.textContent,/Tente/);
touch(700);active.onerror();assert(!active);
touch(700);step(13000);assert(!active);
touch(700);document.hidden=true;events.visibilitychange();assert(!active);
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
vm.runInNewContext(src.replace("const backend='';","const backend='Ollama';"),net);
events.pointerdown(pt(450));
events.pointerup({...pt(450),clientX:180});
assert.equal(nodes.entry.hidden,false);
nodes.question.value='Sagi, quanto é dois mais dois?';
events.submit({preventDefault(){}});
assert.deepEqual(sent,[['/chat',{text:'Sagi, quanto é dois mais dois?'}]]);
setImmediate(()=>{
 assert.equal(nodes.caption.textContent,'Quatro!');
 assert.equal(nodes.entry.hidden,true);
 console.log('OK · texto digitado, envio ao servidor e resposta na legenda');
});
