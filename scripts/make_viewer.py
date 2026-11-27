import base64, json, os
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
b64 = lambda p: base64.b64encode(open(os.path.join(W, p), "rb").read()).decode()
hot = json.load(open(os.path.join(W, "hotspots.json")))
fallback = {k: "data:image/png;base64," + b64(f"lamps/{k}.png") for k in ["60x", "T4c", "F24x", "F22x", "P300c"]}
import glob
SETDEF = [
 dict(key="backdrop", name="Seamless Backdrop Interview", short="Seamless paper backdrop with stool and boom mic",
      desc="Seamless paper backdrop that curves onto the floor, with a high stool, a boom mic and a small side table. Clean look for interviews and portraits; the diffusion panel hangs overhead as one big soft source. Pick any backdrop colour.",
      state=dict(curtains="open", carpet=False, diffusion=True),
      colors=[dict(label="Backdrop colour", mats=["SETMAT_backdrop"], default="#9a9da3")]),
 dict(key="blackout", name="Blackout Podcast, High Table", short="Black curtains and carpet, tall walnut table",
      desc="All-black set: curtains closed and black carpet on. A tall walnut table with three bar stools and mic arms, lit by a large overhead soft source and gridded side lights.",
      state=dict(curtains="closed", carpet=True, diffusion=False), colors=[]),
 dict(key="podcast02", name="Podcast 02, Slat Wall & Round Table", short="Oak slat wall, screen, round table and rug",
      desc="Black curtains with a vertical oak slat wall, warm LED strip and screen behind a round dark table, two chairs, a round grey rug and large plants.",
      state=dict(curtains="closed", carpet=False, diffusion=False), colors=[]),
 dict(key="academy", name="Academy, Whiteboard Lecture", short="White walls, rolling whiteboard, sit-stand table",
      desc="Bright lecture set on white walls and black carpet: a rolling glass whiteboard and a small sit-stand table for the laptop.",
      state=dict(curtains="open", carpet=True, diffusion=False), colors=[]),
 dict(key="keynote", name="Keynote, Colour Wall", short="Colour curtain wall with floor uplights and lectern",
      desc="Row of floor uplights that wash whatever is behind the speaker: the black curtains when they are closed, or the white wall when you open them. Includes a rolling lectern and a taped floor mark. Pick the uplight colour to match the brand.",
      state=dict(curtains="closed", carpet=False, diffusion=False),
      colors=[dict(label="Uplight colour", mats=["SETMAT_keynote_glow"], default="#7a2be0")]),
 dict(key="podcast03", name="Podcast 03, Linen Curtains", short="Linen side curtains, white wall, oak table",
      desc="The black curtains are closed along the two long sides only, so the back stays the plain white wall. Linen curtains hang about 50 cm in front of the black ones. Round oak table, office chairs, a braided jute rug, plants and a standing lamp.",
      state=dict(curtains="sides", carpet=False, diffusion=False), colors=[]),
]
PUBLIC = bool(os.environ.get("PUBLIC"))
for sd in SETDEF:
    sd["photos"] = [] if os.environ.get("NOPHOTOS") else ["data:image/jpeg;base64," + b64(f) for f in sorted(os.path.relpath(x, W) for x in glob.glob(os.path.join(W, "sets", sd["key"], "*.jpg")))]
HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VNKR Studio - Lighting setup</title>
<style>
:root{--bg:#e9edf5;--ink:#111;--muted:#5b6270;--blue:#0a5cff;--orange:#ff5a1f;--card:#fff}
*{box-sizing:border-box}html,body{margin:0;height:100%;font-family:Inter,system-ui,sans-serif;background:var(--bg);color:var(--ink)}
#app{display:grid;grid-template-columns:1fr 380px;height:100%}
#stage{position:relative;overflow:hidden}canvas{display:block;width:100%;height:100%}
.pin{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:var(--blue);color:#fff;font:700 12px/26px Inter,system-ui,sans-serif;text-align:center;border:2px solid #fff;box-shadow:0 2px 6px #0004;cursor:pointer;transition:transform .15s,background .15s}
.pin:hover{transform:scale(1.2)}.pin.on{background:var(--orange);transform:scale(1.45);z-index:5;box-shadow:0 0 0 6px #ff5a1f44,0 2px 8px #0005}
#bar{position:absolute;left:16px;bottom:16px;display:flex;gap:8px;flex-wrap:wrap;right:16px}
button{font:600 13px Inter,system-ui,sans-serif;border:0;border-radius:999px;padding:10px 16px;background:var(--blue);color:#fff;cursor:pointer}
button.alt{background:#fff;color:var(--ink);box-shadow:0 1px 4px #0003}button.off{background:#fff;color:var(--ink);box-shadow:0 1px 4px #0003}
#side{min-width:340px;background:var(--card);border-left:1px solid #d7dce6;overflow-y:auto;overflow-x:hidden;padding:20px;min-width:0}select{min-width:0}
#side h1{font-size:15px;margin:0 0 4px}#side .sub{color:var(--muted);font-size:12px;margin-bottom:14px}
.pickrow{display:flex;gap:8px;margin-bottom:14px}
select{flex:1;font:600 14px Inter,system-ui,sans-serif;padding:10px 12px;border-radius:12px;border:1px solid #c9d0de;background:#fff;color:var(--ink)}
.step{padding:10px 14px;background:#fff;color:var(--ink);border:1px solid #c9d0de;box-shadow:none}
#detail{border:1px solid #d7dce6;border-radius:14px;padding:14px}
#detail .ph{width:100%;height:190px;object-fit:contain;background:#fff;border-radius:10px;display:block;margin-bottom:6px}
#detail .cr{font-size:10px;color:var(--muted);margin-bottom:10px}
#detail .no{display:inline-block;background:var(--orange);color:#fff;border-radius:999px;padding:2px 9px;font-weight:700;font-size:12px}
#detail h2{font-size:17px;margin:8px 0 6px}#detail p{margin:0 0 8px;color:#38404d;font-size:13px;line-height:1.5}
#detail .note{background:#fff6e5;border:1px solid #f1d9a6;border-radius:8px;padding:8px 10px;font-size:12px;color:#6b4f12}
#detail a{font-size:13px;font-weight:600;color:var(--blue);text-decoration:none}
.sec{cursor:pointer;user-select:none;display:flex;justify-content:flex-start;align-items:center;gap:8px}.sec .chev{display:inline-block;font-size:12px;transition:transform .15s}.sec[aria-expanded=true] .chev{transform:rotate(90deg)}.sec:hover{color:var(--ink)}.sec:focus-visible{outline:2px solid var(--blue);border-radius:6px}
.sec{font:700 11px "Space Mono",ui-monospace,monospace;letter-spacing:.08em;color:var(--muted);margin:22px 0 8px;text-transform:uppercase}
.row{display:flex;gap:10px;align-items:flex-start;padding:10px;border-radius:12px;border:2px solid transparent;cursor:pointer}.row:hover{background:#f3f6fd}.row.on{border-color:var(--blue);background:#eef3ff}
.row .n{flex:none;width:24px;height:24px;border-radius:50%;background:var(--blue);color:#fff;font:700 11px/24px Inter,system-ui,sans-serif;text-align:center}.row.on .n{background:var(--orange)}
.row b{display:block;font-size:13px}.row.on b{color:var(--blue)}.row small{display:block;color:var(--muted);font-size:12px;margin-top:2px;line-height:1.35}
.tabs{display:flex;gap:6px;margin-bottom:14px;background:#eef1f7;padding:4px;border-radius:999px}
.tab{flex:1;background:transparent;color:var(--muted);box-shadow:none;padding:8px 10px}.tab.on{background:#fff;color:var(--ink);box-shadow:0 1px 4px #0002}
.scard{display:flex;gap:10px;padding:8px;border-radius:12px;border:2px solid transparent;cursor:pointer;align-items:center;margin-bottom:4px}.scard:hover{background:#f3f6fd}.scard.on{border-color:var(--blue);background:#eef3ff}
.scard img{width:64px;height:48px;object-fit:cover;border-radius:8px;flex:none;background:#ddd}.scard b{display:block;font-size:13px}.scard small{color:var(--muted);font-size:12px;line-height:1.3;display:block}
#setdetail{border:1px solid #d7dce6;border-radius:14px;padding:14px;margin-bottom:16px}#setdetail h2{font-size:17px;margin:0 0 6px}#setdetail p{margin:0 0 8px;color:#38404d;font-size:13px;line-height:1.5}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.chip{font-size:11px;background:#eef1f7;border-radius:999px;padding:3px 9px;color:#38404d}
.gal{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}.gal img{width:100%;height:84px;object-fit:cover;border-radius:8px;cursor:zoom-in}
.colorrow{margin-top:12px}.colorrow label{font-size:12px;font-weight:600;display:block;margin-bottom:6px}
.sw{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.sw button{width:26px;height:26px;padding:0;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px #c9d0de}
input[type=color]{width:38px;height:30px;border:0;padding:0;background:none;cursor:pointer}
#lb{position:fixed;inset:0;background:#000c;display:none;align-items:center;justify-content:center;z-index:50;cursor:zoom-out}#lb img{max-width:92%;max-height:92%;border-radius:10px}
.pw{flex:none;width:30px;height:18px;border-radius:999px;background:#c9d0de;position:relative;padding:0;margin-left:auto;transition:background .15s;align-self:center}
.pw::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:#fff;transition:left .15s;box-shadow:0 1px 2px #0004}
.pw.on{background:var(--blue)}.pw.on::after{left:14px}
.sec .pw{margin-left:auto}
.lampctl{display:flex;align-items:center;gap:10px;margin:10px 0 4px;padding:10px;background:#f3f6fd;border-radius:12px}
.lampctl b{font-size:13px}.lampctl .pw{margin-left:auto}
.rgb{margin:6px 0 10px}.rgb label{font-size:12px;font-weight:600;display:block;margin-bottom:6px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-left:6px;vertical-align:middle;box-shadow:0 0 0 1px #0003}
.pin.off{background:#9aa3b5;opacity:.85}
#app:not(.custom) .pw,#app:not(.custom) .lampctl,#app:not(.custom) .rgb,#app:not(.custom) #alllights{display:none}
#app.custom .hint{display:none}.hint{font-size:12px;color:var(--muted);background:#f3f6fd;border-radius:10px;padding:8px 10px;margin-top:10px}
[hidden]{display:none!important}
#loading{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:600 14px Inter,system-ui,sans-serif;color:var(--muted);pointer-events:none;z-index:4}
.fsbtn{display:none}
@media(max-width:800px){
 html,body{overflow:hidden;overscroll-behavior:none}
 #app{grid-template-columns:1fr;grid-template-rows:52% 1fr;grid-template-rows:52dvh 1fr;height:100%;height:100dvh}
 #app.full{grid-template-rows:1fr 0}
 #side{border-left:0;border-top:1px solid #d7dce6;min-width:0;padding:14px;min-height:0}
 #bar{left:10px;right:10px;bottom:10px;gap:6px}
 button{font-size:12px;padding:8px 12px}
 .pin{width:26px;height:26px;margin:-13px 0 0 -13px;line-height:22px;font-size:12px}
 #detail .ph{height:140px}.gal img{height:70px}
 .tabs{position:sticky;top:-14px;z-index:3}
 .fsbtn{display:block;position:absolute;top:10px;right:10px;z-index:5}
}
</style></head><body><div id="app"><div id="stage"><div id="loading">Loading 3D studio&hellip;</div><button id="fs" class="alt fsbtn" aria-label="Toggle full screen 3D">Full 3D</button><div id="bar"><button id="curt">Open curtains</button><button id="carpet" class="off">Black carpet: off</button><button id="diff" class="off">Diffusion panel: off</button><button id="mode" class="off">Change lighting</button><button id="alllights">All lights: on</button><button id="reset" class="alt">Reset camera</button></div></div>
<aside id="side"><h1>VNKR Studio</h1><div class="tabs"><button class="tab on" data-t="lights">Lights</button><button class="tab" data-t="sets">Set examples</button></div>
<div id="pane-lights"><div class="sub">Pick a light from the menu or click a number in the 3D studio.</div>
<div class="pickrow"><button class="step" id="prev" aria-label="Previous light">&#8592;</button><select id="pick" aria-label="Select a light"></select><button class="step" id="next" aria-label="Next light">&#8594;</button></div>
<div id="detail"></div><div id="list"></div></div>
<div id="pane-sets" hidden><div class="sub">Example set-ups built in this studio. Pick one to place it in the 3D model.</div><div id="setdetail" hidden></div><div id="setlist"></div></div></aside></div><div id="lb"><img alt=""></div>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/environments/RoomEnvironment.js"></script>
<script>
const HOT=__HOT__, FB=__FB__, GLB="__GLB__";
const stage=document.getElementById('stage');
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,innerWidth<800?1.5:2));
renderer.outputEncoding=THREE.sRGBEncoding;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
stage.prepend(renderer.domElement);renderer.domElement.style.touchAction='none';
const scene=new THREE.Scene();scene.background=new THREE.Color(0xe9edf5);
try{const pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromScene(new THREE.RoomEnvironment(),0.04).texture}catch(e){scene.add(new THREE.HemisphereLight(0xffffff,0x8a8f99,.9))}
const sun=new THREE.DirectionalLight(0xffffff,.55);sun.position.set(4,9,6);scene.add(sun);
const cam=new THREE.PerspectiveCamera(38,1,.1,100);
const HOME={pos:new THREE.Vector3(10.5,6.6,7.2),tgt:new THREE.Vector3(3,1.3,-1.6)};cam.position.copy(HOME.pos);
const ctl=new THREE.OrbitControls(cam,renderer.domElement);ctl.target.copy(HOME.tgt);ctl.enableDamping=true;ctl.maxPolarAngle=Math.PI*.49;ctl.minDistance=2;ctl.maxDistance=22;
let LIGHTING=false;const LS={};HOT.forEach(h=>LS[h.n]={on:true,color:h.color,b:1});const lampMats={},lampLights={},REAL=innerWidth>=800;
const envMats=[];let envBase=1;
function lampColor(h){return h.colorable?LS[h.n].color:null}
function applyLamp(n){const h=HOT.find(x=>x.n===n),st=LS[n],k=st.on?st.b:0;(lampMats[n]||[]).forEach(m=>{const o=m.userData.orig;if(k>0){m.emissive.copy(h.colorable?new THREE.Color(st.color).convertSRGBToLinear():o);m.emissiveIntensity=(h.colorable?1.5:o.i)*Math.min(1.5,k)}else{m.emissive.setRGB(0,0,0);m.emissiveIntensity=0}m.needsUpdate=true});
  const L=lampLights[n];if(L){L.visible=k>0&&LIGHTING;L.intensity=(L.userData.base||1)*k;if(h.colorable)L.color.set(st.color)}
  const pin=pins.find(p=>p.h.n===n);if(pin)pin.e.classList.toggle('off',!st.on);
  document.querySelectorAll('.pw[data-n="'+n+'"]').forEach(b=>{b.classList.toggle('on',st.on);b.setAttribute('aria-pressed',st.on)});
  document.querySelectorAll('.br[data-n="'+n+'"]').forEach(r=>{r.value=Math.round(st.b*100);const o=document.getElementById('brv');if(o&&r.dataset.main)o.textContent=Math.round(st.b*100)+'%'});
  document.querySelectorAll('.dot[data-n="'+n+'"]').forEach(d=>d.style.background=st.on?st.color:'#bbb');updateMood()}
function updateMood(){const on=HOT.filter(h=>LS[h.n].on).length,avg=HOT.reduce((t,h)=>t+(LS[h.n].on?Math.min(1,LS[h.n].b):0),0)/HOT.length,f=LIGHTING?0.42+0.58*avg:1;envMats.forEach(m=>m.envMapIntensity=f);sun.intensity=.55*f;
  const b=document.getElementById('alllights');b.textContent='All lights: '+(on===HOT.length?'on':on===0?'off':on+' on');b.className=on?'':'off';
  document.querySelectorAll('.sec').forEach(hd=>{const m=hd.dataset.m;if(!m)return;const arr=groups[m];const a=arr.every(h=>LS[h.n].on);const pw=hd.querySelector('.pw');if(pw)pw.classList.toggle('on',a)})}
function setLamp(n,on){LS[n].on=on;if(on&&LS[n].b<=0)LS[n].b=1;applyLamp(n)}
function setBright(n,v){LS[n].b=v;LS[n].on=v>0;applyLamp(n)}
function resetLighting(){HOT.forEach(h=>{LS[h.n].on=true;LS[h.n].b=1;LS[h.n].color=h.color;applyLamp(h.n)});const ci=document.getElementById('lampcol');if(ci){const h=HOT.find(x=>x.n===+document.getElementById('pick').value);if(h)ci.value=h.color}}
function setColorLamp(n,hex){LS[n].color=hex;LS[n].on=true;applyLamp(n)}
let mixer,actions=[],open=false,carpetObj=null,diffObj=null,model=null;const mats={},setRoots={},backCurt=[];let washOn=false;const SETS=__SETS__;
new THREE.GLTFLoader().parse(Uint8Array.from(atob(GLB.split(',')[1]),c=>c.charCodeAt(0)).buffer,'',g=>{
  model=g.scene;scene.add(model);const ld=document.getElementById('loading');if(ld)ld.remove();carpetObj=model.getObjectByName('FLOOR_carpet_black');if(carpetObj)carpetObj.visible=false;diffObj=model.getObjectByName('DIFFUSION_panel');if(diffObj)diffObj.visible=false;
  model.traverse(o=>{if(o.isMesh)[].concat(o.material).forEach(m=>{mats[m.name]=m;if(m.name==='diffusion_fabric'){m.transparent=true;m.depthWrite=false;m.side=THREE.DoubleSide}})});
  model.traverse(o=>{if(o.isMesh)[].concat(o.material).forEach(m=>{if(m.isMeshStandardMaterial&&envMats.indexOf(m)<0)envMats.push(m);const mm=/^LAMPEM_(\d+)/.exec(m.name);if(mm){const n=+mm[1];if(!m.userData.orig){m.userData.orig=m.emissive.clone();m.userData.orig.i=m.emissiveIntensity;(lampMats[n]=lampMats[n]||[]).push(m)}}})});
  if(REAL)HOT.forEach(h=>{const L=new THREE.SpotLight(0xfff1dd,h.colorable?1.0:0.6,9,h.model==='Amaran T4c'?1.25:0.85,0.7,1.6);L.position.set(...h.lightpos);const tgt=new THREE.Object3D();tgt.position.set(h.lightpos[0]+h.lightdir[0]*3,h.lightpos[1]+h.lightdir[1]*3,h.lightpos[2]+h.lightdir[2]*3);scene.add(tgt);L.target=tgt;L.userData.base=L.intensity;if(h.colorable)L.color.set(h.color);scene.add(L);lampLights[h.n]=L});
  HOT.forEach(h=>applyLamp(h.n));
  ['CURTAIN_left_back','CURTAIN_right_back','CURTAIN_rail_back_L','CURTAIN_rail_back_R'].forEach(n=>{const o=model.getObjectByName(n);if(o)backCurt.push(o)});
  SETS.forEach(s=>{const r=model.getObjectByName('SET_'+s.key);if(r){r.visible=false;setRoots[s.key]=r}});
  if(g.animations.length){mixer=new THREE.AnimationMixer(model);actions=g.animations.map(c=>{const a=mixer.clipAction(c);a.setLoop(THREE.LoopOnce);a.clampWhenFinished=true;a.play();a.paused=true;a.time=c.duration;return a});open=true;mixer.update(0);setCurtLabel()}
  select(+document.getElementById('pick').value||1,false)});
const clock=new THREE.Clock();
function setCurtLabel(){document.getElementById('curt').textContent=open?'Close curtains':'Open curtains'}
function toggleCurtains(){open=!open;updateWash();actions.forEach(a=>{a.paused=false;a.timeScale=open?1:-1;const d=a.getClip().duration;if(open&&a.time>=d)a.time=0;if(!open&&a.time<=0)a.time=d;a.play()});setCurtLabel()}
document.getElementById('curt').onclick=toggleCurtains;
function setCarpet(v){if(!carpetObj)return;carpetObj.visible=v;const b=document.getElementById('carpet');b.textContent='Black carpet: '+(v?'on':'off');b.className=v?'':'off'}
function setDiff(v){if(!diffObj)return;diffObj.visible=v;const b=document.getElementById('diff');b.textContent='Diffusion panel: '+(v?'on':'off');b.className=v?'':'off'}
function setBackCurt(v){backCurt.forEach(o=>o.visible=v)}
function setCurtains(v){if(v!==open&&actions.length)toggleCurtains();updateWash()}
document.getElementById('carpet').onclick=()=>setCarpet(!(carpetObj&&carpetObj.visible));
function setCustom(v){LIGHTING=v;document.getElementById('app').classList.toggle('custom',v);const m=document.getElementById('mode');m.textContent=v?'Default lighting':'Change lighting';m.className=v?'':'off';if(!v)resetLighting();else HOT.forEach(h=>applyLamp(h.n))}
document.getElementById('mode').onclick=()=>setCustom(!LIGHTING);
document.getElementById('alllights').onclick=()=>{const nx=!HOT.every(h=>LS[h.n].on);HOT.forEach(h=>setLamp(h.n,nx))};
document.getElementById('diff').onclick=()=>setDiff(!(diffObj&&diffObj.visible));
function homePos(){const a=cam.aspect,k=a<1.3?Math.min(1.5,1+0.5*(1.3/a-1)):1;return HOME.tgt.clone().add(HOME.pos.clone().sub(HOME.tgt).multiplyScalar(k))}
document.getElementById('reset').onclick=()=>{goTo(HOME.tgt,homePos())};
document.getElementById('fs').onclick=e=>{const a=document.getElementById('app');a.classList.toggle('full');e.target.textContent=a.classList.contains('full')?'Show panel':'Full 3D';setTimeout(resize,30)};
// hotspots + dropdown
const pins=HOT.map(h=>{const e=document.createElement('div');e.className='pin';e.textContent=h.n;e.onclick=()=>select(h.n);stage.appendChild(e);return{h,e,v:new THREE.Vector3(...h.pos)}});
const pick=document.getElementById('pick');const groups={};HOT.forEach(h=>(groups[h.name]=groups[h.name]||[]).push(h));
Object.entries(groups).forEach(([m,arr])=>{const og=document.createElement('optgroup');og.label=m+' ('+arr.length+')';arr.forEach(h=>{const o=document.createElement('option');o.value=h.n;o.textContent='#'+h.n+'  '+h.name;og.appendChild(o)});pick.appendChild(og)});
const list=document.getElementById('list');
const gm={};
function openGroup(name,open){const g=gm[name];if(!g)return;g.head.setAttribute('aria-expanded',open?'true':'false');g.body.hidden=!open}
Object.entries(groups).forEach(([m,arr])=>{const head=document.createElement('div');head.className='sec';head.setAttribute('role','button');head.tabIndex=0;head.setAttribute('aria-expanded','false');
  head.dataset.m=m;head.innerHTML='<span>Lights - '+m+' ('+arr.length+')</span><span class="chev" aria-hidden="true">&#9656;</span><button class="pw on" aria-label="Turn all '+m+' lights on or off"></button>';head.querySelector('.pw').onclick=e=>{e.stopPropagation();const nx=!arr.every(h=>LS[h.n].on);arr.forEach(h=>setLamp(h.n,nx))};list.appendChild(head);
  const body=document.createElement('div');body.hidden=true;list.appendChild(body);gm[m]={head,body};
  const tg=()=>openGroup(m,body.hidden);head.onclick=e=>{if(e.target.closest('.pw'))return;tg()};head.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tg()}};
  arr.forEach(h=>{const r=document.createElement('div');r.className='row';r.dataset.n=h.n;r.innerHTML='<span class="n">'+h.n+'</span><span><b>'+h.name+(h.colorable?'<i class="dot" data-n="'+h.n+'" style="background:'+h.color+'"></i>':'')+'</b><small>'+h.role+'</small></span><button class="pw on" data-n="'+h.n+'" aria-label="Turn light '+h.n+' on or off" aria-pressed="true"></button>';r.onclick=e=>{if(e.target.closest('.pw')){setLamp(h.n,!LS[h.n].on);return}select(h.n)};body.appendChild(r)})});
pick.onchange=()=>select(+pick.value);
document.getElementById('prev').onclick=()=>select((+pick.value+HOT.length-2)%HOT.length+1);
document.getElementById('next').onclick=()=>select(+pick.value%HOT.length+1);
// highlight (pulserende oranje box om de gekozen lamp)
let glow=null;const glowMat=new THREE.MeshBasicMaterial({color:0xff5a1f,transparent:true,opacity:.35,depthTest:false});
function setGlow(h){if(glow){scene.remove(glow);glow=null}if(!model)return;const node=model.getObjectByName(h.node);if(!node)return;
  const b=new THREE.Box3().setFromObject(node);const sz=b.getSize(new THREE.Vector3()).addScalar(.18);const c=b.getCenter(new THREE.Vector3());
  glow=new THREE.Group();const m=new THREE.Mesh(new THREE.BoxGeometry(sz.x,sz.y,sz.z),glowMat);m.renderOrder=999;glow.add(m);
  const ed=new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry),new THREE.LineBasicMaterial({color:0xff5a1f,depthTest:false}));ed.renderOrder=1000;glow.add(ed);
  glow.position.copy(c);scene.add(glow);return c}
let tween=null;
function goTo(tgt,pos){tween={t:0,t0:ctl.target.clone(),t1:tgt.clone(),p0:cam.position.clone(),p1:pos.clone()}}
function select(n,fly=true){const h=HOT.find(x=>x.n===n);pins.forEach(p=>p.e.classList.toggle('on',p.h.n===n));pick.value=n;document.querySelectorAll('.row').forEach(r=>r.classList.toggle('on',+r.dataset.n===n));if(fly)openGroup(h.name,true);if(fly)document.getElementById('side').scrollTo({top:0,behavior:'smooth'});
  setGlow(h);
  const img=h.photo?'<img class="ph" src="'+h.photo+'" alt="'+h.name+'" onerror="this.onerror=null;this.src=FB[\''+h.key+'\']">':'<img class="ph" src="'+FB[h.key]+'" alt="'+h.name+'">';
  document.getElementById('detail').innerHTML=img+'<div class="cr">'+h.photo_credit+'</div><span class="no">'+h.n+'</span><h2>'+h.name+'</h2><p>'+h.description+'</p>'+(h.note?'<div class="note">'+h.note+'</div><br>':'')+'<a href="'+h.link+'" target="_blank" rel="noopener">Official product page &#8599;</a>'+lampCtl(h);bindLampCtl(h)}
function lampCtl(h){const st=LS[h.n];let t='<div class="hint">Press <b>Change lighting</b> to switch this light, set its brightness'+(h.colorable?' and RGB colour':'')+'.</div><div class="lampctl"><b>Light #'+h.n+'</b><button class="pw'+(st.on?' on':'')+'" data-n="'+h.n+'" data-main="1" aria-label="Turn light '+h.n+' on or off" aria-pressed="'+st.on+'"></button></div><div class="rgb"><label>Brightness <span id="brv">'+Math.round(st.b*100)+'%</span></label><input type="range" class="br" data-n="'+h.n+'" data-main="1" min="0" max="150" step="5" value="'+Math.round(st.b*100)+'" aria-label="Brightness of light '+h.n+'" style="width:100%"></div>';
  if(h.colorable)t+='<div class="rgb"><label>RGB colour</label><div class="sw"><input type="color" id="lampcol" value="'+st.color+'" aria-label="Light colour">'+['#ffffff','#ff2a2a','#ff8a1f','#ffd21f','#2fd36a','#1fd2d2','#2a6bff','#8a2aff','#ff3fa8'].map(x=>'<button data-c="'+x+'" style="background:'+x+'" aria-label="'+x+'"></button>').join('')+'</div></div>';return t}
function bindLampCtl(h){const d=document.getElementById('detail');d.querySelector('.pw[data-main]').onclick=()=>setLamp(h.n,!LS[h.n].on);d.querySelector('.br[data-main]').oninput=e=>setBright(h.n,e.target.value/100);const ci=document.getElementById('lampcol');if(ci){ci.oninput=()=>setColorLamp(h.n,ci.value);d.querySelectorAll('.rgb .sw button').forEach(b=>b.onclick=()=>{ci.value=b.dataset.c;setColorLamp(h.n,b.dataset.c)})}}
// ---- tabs, sets ----
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x===t));document.getElementById('pane-lights').hidden=t.dataset.t!=='lights';document.getElementById('pane-sets').hidden=t.dataset.t!=='sets'});
const lb=document.getElementById('lb');lb.onclick=()=>lb.style.display='none';
function openPhoto(src){lb.querySelector('img').src=src;lb.style.display='flex'}
const kLights=[],washes=[];
function updateWash(){washes.forEach(w=>{w.position.z=open?-3.46:-3.30})}
function makeWashTexture(){const c=document.createElement('canvas');c.width=128;c.height=256;const x=c.getContext('2d');
  x.translate(64,256);x.scale(1,2.4);const g=x.createRadialGradient(0,0,0,0,0,100);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(.35,'rgba(255,255,255,.55)');g.addColorStop(1,'rgba(255,255,255,0)');
  x.fillStyle=g;x.fillRect(-64,-256,128,256);const t=new THREE.CanvasTexture(c);return t}
const washTex=makeWashTexture();
for(let i=0;i<6;i++){const m=new THREE.MeshBasicMaterial({map:washTex,color:0x7a2be0,transparent:true,opacity:.85,depthWrite:false});const w=new THREE.Mesh(new THREE.PlaneGeometry(1.0,2.5),m);w.position.set(1.2+i*.72,1.25,-3.30);w.visible=false;w.renderOrder=5;scene.add(w);washes.push(w)}
function setColor(s,c,hex){c.value=hex;c.mats.forEach(n=>Object.entries(mats).forEach(([k,m])=>{if(k.indexOf(n)===0){if(n.indexOf('glow')>-1){m.emissive.set(hex).convertSRGBToLinear();m.emissiveIntensity=3}else{m.color.set(hex).convertSRGBToLinear()}}}));
  kLights.forEach(l=>l.color.set(hex).convertSRGBToLinear());washes.forEach(w=>w.material.color.set(hex).convertSRGBToLinear())}
function chip(t){return '<span class="chip">'+t+'</span>'}
function applySet(key){
  Object.entries(setRoots).forEach(([k,o])=>o.visible=(k===key));kLights.forEach(l=>l.visible=(key==='keynote'));washOn=(key==='keynote');setBackCurt(true);washes.forEach(w=>w.visible=washOn);
  document.querySelectorAll('.scard').forEach(c=>c.classList.toggle('on',c.dataset.k===(key||'none')));
  const box=document.getElementById('setdetail');
  const s=SETS.find(x=>x.key===key);
  if(!s){box.hidden=true;return}
  setCurtains(s.state.curtains==='open');setBackCurt(s.state.curtains!=='sides');setCarpet(s.state.carpet);setDiff(s.state.diffusion);updateWash();
  let h='<h2>'+s.name+'</h2><p>'+s.desc+'</p><div class="chips">'+chip('Curtains: '+(s.state.curtains==='sides'?'sides only':s.state.curtains))+chip('Black carpet: '+(s.state.carpet?'on':'off'))+chip('Diffusion panel: '+(s.state.diffusion?'on':'off'))+'</div>';
  s.colors.forEach((c,i)=>{h+='<div class="colorrow"><label>'+c.label+'</label><div class="sw"><input type="color" id="col'+i+'" value="'+(c.value||c.default)+'" aria-label="'+c.label+'">'+['#ffffff','#9a9da3','#222222','#d9362b','#e8892b','#e9c32f','#2f9e5a','#1f6fd6','#5a1fb0','#c93f8f'].map(x=>'<button data-c="'+x+'" style="background:'+x+'" aria-label="'+x+'"></button>').join('')+'</div></div>'});
  if(s.photos.length)h+='<div class="sub" style="margin:14px 0 0">Photos of this set-up at the Studio (vnkr.space/portfolio)</div><div class="gal">'+s.photos.map((p,i)=>'<img src="'+p+'" data-i="'+i+'" alt="'+s.name+' photo '+(i+1)+'">').join('')+'</div>';
  box.innerHTML=h;box.hidden=false;
  box.querySelectorAll('.gal img').forEach(im=>im.onclick=()=>openPhoto(im.src));
  s.colors.forEach((c,i)=>{const inp=document.getElementById('col'+i);inp.oninput=()=>setColor(s,c,inp.value);box.querySelectorAll('.sw button').forEach(b=>b.onclick=()=>{inp.value=b.dataset.c;setColor(s,c,b.dataset.c)});setColor(s,c,c.value||c.default)});
  box.scrollIntoView({block:'nearest'})}
(function(){const list=document.getElementById('setlist');
  const none=document.createElement('div');none.className='scard on';none.dataset.k='none';none.innerHTML='<span style="width:64px;height:48px;border-radius:8px;background:#eef1f7;flex:none"></span><span><b>No set</b><small>Empty studio</small></span>';none.onclick=()=>applySet(null);list.appendChild(none);
  SETS.forEach(s=>{const c=document.createElement('div');c.className='scard';c.dataset.k=s.key;c.innerHTML=(s.photos[0]?'<img src="'+s.photos[0]+'" alt="">':'<span style="width:64px;height:48px;border-radius:8px;background:#eef1f7;flex:none"></span>')+'<span><b>'+s.name+'</b><small>'+s.short+'</small></span>';c.onclick=()=>applySet(s.key);list.appendChild(c)});
  [-1.9,0,1.9].forEach(dx=>{const l=new THREE.PointLight(0x5a1fb0,1.1,3.2);l.position.set(3+dx,0.4,-2.8);l.visible=false;scene.add(l);kLights.push(l)})})();
function resize(){const w=stage.clientWidth,h=stage.clientHeight;renderer.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}
addEventListener('resize',resize);resize();cam.position.copy(homePos());select(1,false);
const tmp=new THREE.Vector3();
(function loop(){requestAnimationFrame(loop);const dt=clock.getDelta();if(mixer)mixer.update(dt);
  if(tween){tween.t=Math.min(1,tween.t+dt/.8);const k=1-Math.pow(1-tween.t,3);ctl.target.lerpVectors(tween.t0,tween.t1,k);cam.position.lerpVectors(tween.p0,tween.p1,k);if(tween.t>=1)tween=null}
  if(glow){const s=1+.04*Math.sin(performance.now()/180);glow.scale.setScalar(s);glowMat.opacity=.28+.12*Math.sin(performance.now()/180)}
  ctl.update();renderer.render(scene,cam);
  const w=stage.clientWidth,h=stage.clientHeight;pins.forEach(p=>{tmp.copy(p.v).project(cam);p.e.style.display=tmp.z<1?'block':'none';p.e.style.left=((tmp.x+1)/2*w)+'px';p.e.style.top=((1-tmp.y)/2*h)+'px'})})();
</script></body></html>'''
glb = "data:model/gltf-binary;base64," + b64("studio.glb")
html = HTML.replace("__HOT__", json.dumps(hot, ensure_ascii=False)).replace("__FB__", json.dumps(fallback)).replace("__GLB__", glb).replace("__SETS__", json.dumps(SETDEF, ensure_ascii=False))
out = os.path.join(W, "..", "docs", "index.html") if PUBLIC else os.path.join(W, "index.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w").write(html)
print(("PUBLIC " if PUBLIC else "") + os.path.relpath(out), round(len(html)/1e6, 2), "MB")
