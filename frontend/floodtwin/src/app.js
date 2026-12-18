import {agreement} from './agreement.js'
import {makeSurface} from './water.js'
import {graph,derived,paint,locate,label,save} from './features.js'
let waves,lastTick=0,lastFrame=0
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const $=id=>document.getElementById(id),host=$('view'),seek=$('seek'),boxes=[...document.querySelectorAll('#options input')]
// Keep the orthographic camera, controls and raster coordinates on WebGL-free devices.
function rasterRenderer(){
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d')
 const base=document.createElement('canvas'),overlay=document.createElement('canvas')
 for(const c of [base,overlay]){c.width=500;c.height=222}
 let ready=false
 return {domElement:canvas,setPixelRatio(){},setSize(w,h){canvas.width=w;canvas.height=h},
 render(scene,camera){
  if(!active||!ground)return
  if(!ready){
   const context=base.getContext('2d'),img=context.createImageData(500,222)
   for(let i=0;i<111000;i++){
    const shade=Math.max(-15,Math.min(15,(ground[i]-215)*4))
    img.data.set(ground[i]<-9000?[228,236,234,255]:road[i]>32?[158,171,174,255]:eligible[i]?[189+shade,210+shade,181+shade,255]:[244,241,227,255],i*4)
   }
   context.putImageData(img,0,0);ready=true
  }
  camera.updateMatrixWorld()
  const scale=canvas.width*camera.zoom/(camera.right-camera.left)
  ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#e2eae9';ctx.fillRect(0,0,canvas.width,canvas.height)
  ctx.setTransform(scale,0,0,scale,canvas.width/2-camera.position.x*scale,canvas.height/2-camera.position.z*scale)
  ctx.imageSmoothingEnabled=false
  overlay.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(buf.buffer),500,222),0,0)
  ctx.drawImage(base,0,0);ctx.drawImage(overlay,0,0)
  for(const m of markers.children){
   ctx.fillStyle='#'+m.material.color.getHexString()
   ctx.beginPath();ctx.arc(m.position.x,m.position.z,3,0,2*Math.PI);ctx.fill()
   ctx.lineWidth=1/scale;ctx.strokeStyle='#243342';ctx.stroke()
  }
 }}
}
const scene=new T.Scene()
let gl,flat=false
try{gl=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}
catch{
 flat=true;gl=rasterRenderer()
 for(const id of ['orbit','trees','buildings','feature'])$(id).style.display='none'
 $('layer').value='map'
 $('layer').querySelector('option[value=surface]').disabled=true
 document.querySelector('.tag').textContent='2D · WebGL unavailable'
}
gl.setPixelRatio(Math.min(devicePixelRatio,1.5));host.append(gl.domElement)
scene.background=new T.Color(0xe2eae9)
const sun=new T.DirectionalLight(0xfff4de,1.75);sun.position.set(-220,420,130);scene.add(sun,new T.HemisphereLight(0xffffff,0xc4d0d0,1.9))
let camera,ctrl,terrain,root,ground,sites,active,baseline,depth,probe=-1,seq=0,timer,down,dirty=true
const buf=new Uint8Array(500*222*4),tex=new T.DataTexture(buf,500,222)
tex.colorSpace=T.SRGBColorSpace;tex.needsUpdate=true
const draw=()=>{dirty=true}
function render(now=0){
 if(timer&&waves?.surface.visible&&now-lastTick>32){
  const blend=timer?Math.min(1,(now-lastFrame)*parseInt($('speed').value)/500):0
  waves.tick(now,blend);lastTick=now;dirty=true
 }
 if(dirty&&camera){
 const width=camera.isOrthographicCamera?(camera.right-camera.left)/camera.zoom:2*camera.position.distanceTo(ctrl.target)*Math.tan(camera.fov*Math.PI/360)*camera.aspect
 const metres=[1,2,5,10,20,50,100,200,500].filter(n=>n*host.clientWidth/width<=110).pop()||1
 $('scale').style.width=(metres*host.clientWidth/width)+'px';$('scale').textContent=metres+' m'
 gl.render(scene,camera);$('arrow').style.transform='rotate('+(-ctrl.getAzimuthalAngle())+'rad)';dirty=false}requestAnimationFrame(render)}
function resize(){
 let w=host.clientWidth,h=host.clientHeight;if(!w||!h)return
 gl.setSize(w,h);const aspect=w/h,half=Math.max(125,270/aspect)
 if(camera.isPerspectiveCamera)camera.aspect=aspect
 else Object.assign(camera,{left:-half*aspect,right:half*aspect,top:half,bottom:-half})
 camera.updateProjectionMatrix();draw()
}
function view(plan){
 if(flat)plan=true
 ctrl?.dispose()
 camera=plan?new T.OrthographicCamera(-1,1,1,-1,.1,4000):new T.PerspectiveCamera(38,1,.35,4000)
 if(plan){camera.up.set(0,0,-1);camera.position.set(250,600,111)}
 else{let k=Math.max(1,1.94*host.clientHeight/host.clientWidth);camera.position.set(250+45*k,292*k,111+380*k)}
 ctrl=new OrbitControls(camera,gl.domElement);ctrl.target.set(250,3,111);ctrl.maxPolarAngle=1.48;ctrl.enableRotate=!plan;ctrl.minDistance=4;ctrl.maxDistance=2200;ctrl.maxZoom=45;ctrl.minZoom=.45;ctrl.addEventListener('change',draw);ctrl.update();resize()
 $('plan').classList.toggle('on',plan);$('orbit').classList.toggle('on',!plan)
}
view(false);new ResizeObserver(resize).observe(host);render()
$('orbit').onclick=()=>view(false);$('plan').onclick=()=>view(true);$('home').onclick=()=>view(camera.isOrthographicCamera)
$('toggle').onclick=()=>$('panel').classList.toggle('hidden')
if(innerWidth<=650)$('toggle').click()
function shade(mesh,coverage){
 const interior=new T.DataTexture(coverage,500,222,T.RedFormat);interior.needsUpdate=true
 const mat=mesh.material.clone()
 mat.onBeforeCompile=shader=>{
 shader.uniforms.flood={value:tex};shader.uniforms.boundsMap={value:interior}
 shader.vertexShader='varying vec2 ft;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nft=position.xz/vec2(500.,222.);')
 shader.fragmentShader='uniform sampler2D boundsMap;uniform sampler2D flood; varying vec2 ft;\n'+shader.fragmentShader.replace('#include <opaque_fragment>','vec4 tint=texture2D(flood,ft); if(texture2D(boundsMap,ft).r<0.001) outgoingLight=vec3(.33,.39,.34)*(.95+.05*step(.5,fract((ft.x*500.+ft.y*222.)*.32))); outgoingLight=mix(outgoingLight,tint.rgb,tint.a);\n#include <opaque_fragment>')
 };mesh.material=mat
}
function stop(){clearInterval(timer);timer=null;if(waves)waves.tick(performance.now(),0);draw();$('play').textContent='▶ Play'}
const fmt=x=>Number(x||0).toLocaleString('en-US',{maximumFractionDigits:1})
async function read(url,binary=false){const r=await fetch(url);if(!r.ok)throw Error('Cannot open '+url);return binary?r.arrayBuffer():r.json()}
const markers=new T.Group();scene.add(markers)
function showSites(mask){
 for(let m of markers.children){m.geometry.dispose();m.material.dispose()}
 markers.clear()
 const selectedSites=customMode()&&points.length?points.map(([k,i])=>[{1:'Inlet',2:'Pavement',4:'Detention'}[k],i%500+.5,ground[i]-211,Math.floor(i/500)+.5]):sites
 for(const [kind,x,y,z] of selectedSites){
 let j=['Inlet','Pavement','Detention'].indexOf(kind)
 if(!(mask&(1<<j)))continue
 let m=new T.Mesh(new T.OctahedronGeometry(2.5),new T.MeshBasicMaterial({color:[0xff722a,0xffc800,0xcb427e][j]}));m.position.set(x,y+4,z);markers.add(m)
 }
}
function fail(e){stop();$('loading').classList.remove('hidden');$('loading').textContent=e.message+' · Reload to retry.'}
const inBrowser=document.body.dataset.worker==='true'
let customKey='',job='',computed,cancelWorker
function compute(cfg){
 return new Promise((resolve,reject)=>{
  const worker=new Worker('rain-worker.js')
  function finish(error,result){
   worker.terminate()
   cancelWorker=null
   if(error)reject(error)
   else resolve(result)
  }
  cancelWorker=()=>finish(Error('Cancelled · previous result retained'))
  worker.onerror=()=>finish(Error('Worker failed. Reload the page and retry.'))
  worker.onmessage=({data})=>{
   if(data.progress)$('progress').textContent=data.progress
   else finish(data.error?Error(data.error):null,data)
  }
  worker.postMessage(cfg)
 })
}
async function load(initial=false){
 const custom=$('storm').value==='custom'
 $('custom').classList.toggle('hidden',!custom)
 if(custom&&!customKey){$('loading').classList.add('hidden');++seq;stop();editor();showSites(maskNow());update();$('desc').textContent='Map retains the last completed result until a new run finishes.';return}
 stop();let id=++seq,era=$('storm').value==='era'
 if(era){let on=boxes.some(b=>b.checked);boxes.forEach(b=>b.checked=on)}
 let mask=boxes.reduce((m,b)=>m+(b.checked?+b.value:0),0)
 editor()
 let base=era?'era0':'base0',key=era?'era'+mask:mask?'plan'+mask:base
 $('loading').textContent='Loading simulation…';$('loading').classList.remove('hidden')
 if(custom){base=customKey+"0";key=customKey+mask}
 let [r,b,data]=custom&&inBrowser?[computed.run,computed.base,computed.buffer]:await Promise.all([read(key+'.json'),read(base+'.json'),read(key+'.bin',true)])
 if(id!==seq)return
 active=r;baseline=b;depth=new Uint16Array(data)
 if(depth.length!==111000*(r.metrics.length+1))throw Error('Incomplete depth frames')
 let fraction=initial?.75:+seek.value/+seek.max
 seek.max=r.metrics.length;seek.value=initial?30:Math.round(fraction*r.metrics.length)
 $('desc').textContent=custom?r.summary.rate+' mm/h · '+r.summary.duration/60+' min + 5 min recession':era?'10 July 2026 · 20–21 UTC. Regional reanalysis, dry start. Upgrades switch as a group.':'15 min rain + 5 min recession. Hypothetical storm on dry ground.'
 fields=derived(depth,111000);quote()
 $('peak').textContent='Peak area '+fmt(r.summary.peak)+' m² · Max depth '+fmt(r.summary.maximum*100)+' cm'
 showSites(mask);update();$('loading').classList.add('hidden')
}
function update(){
 if(!active)return
 const k=+seek.value,m=active.metrics[k-1]||{},b=baseline.metrics[k-1]||{},t=m.time_s||0
 const frame=depth.subarray(k*111000,(k+1)*111000)

 const mode=$('layer').value,tool=toolNow()
 const next=k<active.metrics.length?depth.subarray((k+1)*111000,(k+2)*111000):frame
 waves.surface.visible=mode==='surface'&&!tool
 lastFrame=performance.now()
 const rate=active.summary.rate*(active.summary.pattern?(t<active.summary.duration/2?1.5:.5):1)
 const intensity=active.summary.pattern===2?2*active.summary.rate-rate:rate
 waves.frame(frame,next,t<active.summary.duration?Math.min(1,intensity/60):0)
 paint(buf,mode,frame,ground,fields,active.metrics.length,tool,eligible,zones)
 if(layers[mode]&&!tool){
  const [values,cap]=layers[mode]
  for(let i=0;i<frame.length;i++){
   if(values[i]<0||ground[i]<-9000)continue
   let t=mode==='catchment'?Math.min(1,Math.log1p(values[i])/Math.log1p(cap)):Math.min(1,values[i]/cap)
   if(mode==='basins'&&t<=0)continue
   buf.set([35+215*t,159-70*t,202-168*t,190],4*i)
  }
 }
 const key=$('legend')
 key.innerHTML=tool?'Green · eligible　 Orange · placed':mode==='surface'?'Surface · true depth / click to measure':mode==='terrain'?'Source terrain':mode==='elevation'?'Ground · blue 211 m to gold 220 m':mode==='arrival'||mode==='duration'?'≥ 5 cm · blue 0 to gold '+(active.summary.duration+active.summary.recession)/60+' min':mapLegend
 if(layers[mode]&&!tool)key.textContent=layers[mode][2]
 graph($('chart'),baseline,active,k)
 tex.needsUpdate=true;draw()
 $('stage').textContent=t>active.summary.duration?'Recession':'Rain · '+intensity+' mm/h'
 $('time').textContent=[t,active.summary.duration+active.summary.recession].map(x=>Math.floor(x/60)+':'+String(x%60).padStart(2,'0')).join(' / ')
 $('stats').innerHTML=[['Area ≥ 5 cm',m.wet_area_m2,'m²'],['Road ≥ 5 cm',m.road_m2,'m²'],['Surface water',m.surface_m3,'m³'],['Deepest cell',(m.max_depth_m||0)*100,'cm']].map(([n,x,u])=>'<div>'+n+'<b>'+fmt(x)+' '+u+'</b></div>').join('')
 const pct=100*(m.wet_area_m2||0)/active.summary.area
 $('bar').firstElementChild.style.width=pct+'%'
 $('delta').textContent=fmt(pct)+'% of '+fmt(active.summary.area)+' m² · '+fmt((m.wet_area_m2||0)-(b.wet_area_m2||0))+' m² change from baseline'
 $('ledger').innerHTML=['rain','infiltration','boundary','drain','storage','release','residual'].map(x=>x+'　'+(m[x+'_m3']||0).toFixed(3)).join('<br>')
 inspect()
}
function inspect(){
 if(probe<0)return
 const x=probe%500,z=Math.floor(probe/500)
 const slope=layers.slope[0][probe]
 $('inspect').innerHTML='E '+(779681.5+x)+' · N '+(3307271.5-z)+'<br>'+(ground[probe]<-9000?'Inactive cell':'Ground '+ground[probe].toFixed(2)+' m · <b>'+(depth[+seek.value*111000+probe]/100).toFixed(2)+' cm</b><br>'+(road[probe]>32?'Road · ':'')+(slope>=0?'Slope '+slope.toFixed(1)+'°':'')+' · Peak '+(fields.peak[probe]/100).toFixed(1)+' cm')
}
host.onpointerdown=e=>down=[e.clientX,e.clientY]
host.onpointerup=e=>{
 if(!down||!active||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return
 let rect=host.getBoundingClientRect(),ray=new T.Raycaster()
 ray.setFromCamera({x:(e.clientX-rect.left)*2/rect.width-1,y:1-(e.clientY-rect.top)*2/rect.height},camera)
 if(flat){
  const x=Math.floor(ray.ray.origin.x),y=Math.floor(ray.ray.origin.z)
  if(x>=0&&x<500&&y>=0&&y<222){probe=y*500+x;if(toolNow())place(probe);inspect()}
  return
 }
 const hit=ray.intersectObject(terrain)[0]
 if(hit){probe=Math.min(221,Math.floor(hit.point.z))*500+Math.min(499,Math.floor(hit.point.x));if(toolNow())place(probe);inspect()}
}
seek.oninput=()=>{stop();update()}
$('play').onclick=()=>{
 if(timer)return stop()
 if(!active)return
 if(+seek.value===+seek.max)seek.value=0
 update();$('play').textContent='Ⅱ Pause'
 timer=setInterval(()=>{seek.value=+seek.value+1;update();if(seek.value===seek.max)stop()},500/parseInt($('speed').value))
}
$('speed').onchange=()=>{if(timer){stop();$('play').click()}}
function changed(){if(customMode())$('progress').textContent='';customKey='';load().catch(fail)}
$('storm').onchange=()=>{if(!customMode())$('tool').value=0;changed()}
$('custom').oninput=changed
async function post(url,cfg){
 let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cfg)})
 let obj=await r.json();if(!r.ok)throw Error(obj.error||'Launch with RUN.cmd');return obj
}
$('cancel').onclick=async()=>{if(cancelWorker)return cancelWorker();if(job&&!inBrowser)await post('/cancel/'+job,{})}
$('run').onclick=async()=>{
 const cfg={points,budget:budget(),pattern:+$('pattern').value,soil:+$('soil').value,mask:boxes.reduce((v,b)=>v+(b.checked?+b.value:0),0)}
 for(let id of ['rate','minutes','capacity','depth','extra'])cfg[id]=Number($(id).value)
 if(cfg.pattern&&cfg.rate>100){$('progress').textContent='Reduce mean intensity to 100 mm/h or less for a variable storm.';return}
 let fields=[...document.querySelectorAll('#custom input,#custom select,#editor button,#budget,#run,#storm,#reset,#options input')]
 try{
  $('tool').value=0;update();fields.forEach(e=>e.disabled=true)
  if(inBrowser){
   for(const field of document.querySelectorAll('#custom input')){
    if(!field.value||!Number.isInteger(+field.value)||+field.value<+field.min||+field.value>+field.max)throw Error('Check '+field.parentNode.textContent.trim()+' limits and enter a whole number.')
   }
   job='runBrowser'
   $('cancel').disabled=false
   $('progress').textContent='Loading campus grid…'
   computed=await compute(cfg)
  }else{
  job=(await post('/jobs',cfg)).key;$('cancel').disabled=false
  while(true){
   let state=await read('/jobs/'+job)
   $('progress').textContent=state.progress
   if(state.status==='complete')break
   if(state.status==='stopped')throw Error('Stopped. For missing dependencies use SETUP.cmd.')
   await new Promise(r=>setTimeout(r,700))
  }
  }
  customKey=job;await load();$('progress').textContent='Complete · CSV available'
 }catch(e){$('progress').textContent=e.message}
 finally{job='';fields.forEach(e=>e.disabled=false);editor();$('cancel').disabled=true}
}
boxes.forEach(b=>b.onchange=()=>{if($('storm').value==='era')boxes.forEach(c=>c.checked=b.checked);changed()})
$('reset').onclick=()=>{boxes.forEach(b=>b.checked=false);changed()}
$('export').onclick=()=>{
 if(!active)return
 const keys=Object.keys(active.metrics[0]),a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([[keys.join(','),...active.metrics.map(m=>keys.map(k=>m[k]).join(','))].join('\n')],{type:'text/csv'}));a.download=active.summary.name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
let layers={},eligible,road,catalog,fields,points=[],zones=new Uint8Array(111000),savedMask=0
const mapLegend=$('legend').innerHTML
const maskNow=()=>boxes.reduce((v,b)=>v+(b.checked?+b.value:0),0)
const customMode=()=>$('storm').value==='custom'
const toolNow=()=>customMode()&&!job?+$('tool').value:0
const budget=()=>Math.max(0,Math.min(10000,Math.floor(+$('budget').value)))
const choices=()=>$('storm').value==='era'?catalog.era:catalog.design
function place(i){
 if(points.length>=30){$('hint').textContent='30 sites maximum';return}
 try{
  const next=[...points,[toolNow(),i]]
  locate(next,eligible,road,+$('depth').value)
  points=next;syncPoints()
 }catch(err){$('hint').textContent=err.message}
}
function syncPoints(){
 let layout=locate(points,eligible,road,+$('depth').value);zones=layout.used
 if(points.length)boxes.forEach(b=>b.checked=points.some(([k])=>k===+b.value))
 boxes.forEach(b=>b.disabled=!!points.length)
 $('hint').textContent=points.length?points.length+' placed · '+layout.cost.toFixed(2)+' credits. Orange cells mark treatment.':'Use preset sites or click green ground to replace them.'
 if(points.length)try{localStorage.setItem('ft-layout',JSON.stringify(points))}catch{}
 changed()
}
function price(){
 if(!customMode())return choices().find(r=>r.mask===maskNow())?.credits||0
 if(points.length)return locate(points,eligible,road,+$('depth').value).cost
 return (maskNow()&1?5*8:0)+(maskNow()&2?catalog.design[2].credits:0)+(maskNow()&4?catalog.design[4].credits*+$('depth').value/15:0)
}
function quote(){
 let cost=price()
 $('message').textContent=cost>budget()+.00001?'Exceeds budget by '+(cost-budget()).toFixed(2)+' credits. Reduce the plan or raise the budget.':''
 $('cost').textContent=cost.toFixed(2)+' / '+budget()+' credits'
 $('run').disabled=!!job||cost>budget()+.00001
 $('best').disabled=customMode()
}
function editor(){
 let is=customMode()
 boxes.forEach(b=>b.disabled=!!job||is&&!!points.length)
 if(is&&points.length)boxes.forEach(b=>b.checked=points.some(([k])=>k===+b.value))
 $('reset').disabled=!!job||is&&!!points.length
 quote()
}
$('tool').onchange=()=>{if(toolNow()){view(true);for(let k of ['trees','buildings'])if($(k).classList.contains('on'))$(k).click()}update()}
$('undo').onclick=()=>{points.pop();syncPoints()}
$('clear').onclick=()=>{points=[];$('tool').value=0;syncPoints()}
$('restore').onclick=()=>{try{const v=JSON.parse(localStorage.getItem('ft-layout'));if(!v?.length)throw Error();locate(v,eligible,road,+$('depth').value);points=v;syncPoints()}catch{$('hint').textContent='No saved layout available.'}}
$('budget').oninput=quote
$('best').onclick=()=>{
 const selected=choices().filter(x=>x.credits<=budget()).sort((a,b)=>a.peak-b.peak||a.credits-b.credits)[0]
 boxes.forEach(b=>b.checked=Boolean(selected.mask&+b.value));changed()
 $('message').textContent=label(selected.mask)+' minimizes peak area among affordable saved runs.'
}
$('layer').onchange=()=>update()
$('close').onclick=()=>$('results').close()
$('review').onclick=()=>{
 if(!active)return
 let a=active.summary,b=baseline.summary
 let options=a.name.startsWith('run')?[b,...(a.mask?[a]:[])]:a.name.startsWith('era')?catalog.era:catalog.design
 let range=Object.values(catalog.sensitivity)
 const title=a.name.startsWith('era')?'ERA5 · dry start':'Scenario · '+a.rate+' mm/h'
 $('report').innerHTML='<h2>'+title+' / '+a.duration/60+' min rain</h2><p>Selected plan · '+label(a.mask)+' · '+fmt(a.credits)+' credits. '+fmt(b.peak-a.peak)+' m² reduction in peak area relative to baseline.</p><table><thead><tr><th>Measures</th><th>Credits</th><th>Peak m²</th><th>Max cm</th><th>Peak m³</th></tr></thead><tbody>'+options.map(x=>'<tr style="background:'+(x.name===a.name?'#dcf2e9':x.credits>budget()?'#fff3df':'white')+'"><td>'+label(x.mask)+'</td><td>'+fmt(x.credits)+'</td><td>'+fmt(x.peak)+'</td><td>'+fmt(x.maximum*100)+'</td><td>'+fmt(x.volume)+'</td></tr>').join('')+'</tbody></table><p class=compact>Green marks the displayed run. Amber alternatives exceed '+budget()+' credits. Costs are illustrative. Each peak is taken independently across saved output times.</p><h2>Uncertainty · 15-minute test only</h2><p>Changing one assumption at a time gave '+fmt(Math.min(...range))+'–'+fmt(Math.max(...range))+' m² peak flooded area. This is a sensitivity range.</p><p class=compact>'+Object.entries(catalog.sensitivity).map(([k,v])=>k+' '+fmt(v)+' m²').join(' · ')+'</p><p class=warn>1 m vs 0.5 m peak area differs by 0.38% on the 15-minute test, but 169% on the 1-minute pulse. No field calibration. Wet cells are counted at 5 cm. This model cannot establish safe routes or engineering design levels.</p>'
 $('results').showModal()
}
$('manifest').onclick=()=>save(active.summary.name+'.json',new Blob([JSON.stringify({crs:'EPSG:32643',origin:[779681,3307272,211],threshold_m:.05,grid_m:1,version:'3.0',scenario:active,baseline:baseline.summary,sensitivity:catalog.sensitivity},null,2)]))
$('snapshot').onclick=()=>{gl.render(scene,camera);gl.domElement.toBlob(b=>save(active.summary.name+'-'+seek.value+'.png',b))}
async function init(){
 const [model,g,locations]=await Promise.all([flat?null:new GLTFLoader().loadAsync('campus.glb',e=>{if(e.total)$('loading').textContent='Campus · '+Math.round(100*e.loaded/e.total)+'%'}),read('ground.bin',true),read('sites.json')])
 eligible=new Uint8Array(await read('eligible.bin',true));road=new Uint8Array(await read('road.bin',true));catalog=await read('catalog.json')
 for(let [k,path,cap,title] of [['slope','slope_deg',30,'Slope · blue 0° to red 30°+'],['basins','depression_depth',.4,'Static fill depth · blue 0 to red 40+ cm'],['catchment','contributing_area',1000,'Static D4 · blue 1 to red 1,000+ m² · log']])layers[k]=[new Float32Array(await read(path+'.bin',true)),cap,title]
 ground=new Float32Array(g);sites=locations
 if(flat){
  waves={surface:{visible:false},tick(){},frame(){}}
  await load(true)
  return
 }
 root=model.scene;scene.add(root)
 const features=[]
 root.traverse(o=>{if(/^bldg_\d+$|^Link_\d+_estimated$/.test(o.name))features.push(o)})
 features.sort((a,b)=>a.name.localeCompare(b.name))
 for(const o of features)$('feature').add(new Option(o.name.replace('bldg_','Building ').replace('Link_','Passage ').replace('_estimated',''),o.name))
 $('feature').onchange=()=>{
  if(!$('feature').value)return view(false)
  const obj=root.getObjectByName($('feature').value)
  if(!obj)return
  const target=new T.Box3().setFromObject(obj).getCenter(new T.Vector3())
  if(!$('buildings').classList.contains('on'))$('buildings').click()
  view(false);ctrl.target.copy(target);camera.position.copy(target).add(new T.Vector3(12,60,63));ctrl.update();draw()
 }
 terrain=root.getObjectByName('terrain');shade(terrain,new Uint8Array(await read("interior.bin",true)));waves=makeSurface(terrain)
 for(const key of ['trees','buildings'])$(key).onclick=()=>{const on=$(key).classList.toggle('on');root.traverse(o=>{if(key==='trees'?o.name==='Vegetation':/^bldg_|^Link_/.test(o.name))o.visible=on});draw()}
 draw();await load(true)
}
agreement(read,save)
init().catch(fail)
