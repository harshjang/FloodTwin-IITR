import {headline,describe,timeAxis} from './reading.js'
import {lab} from './lab.js'
import {decodeFlow} from './stream.js'
let packedFlow=null
import {setupComparison,blockageDelta,locateChange} from './comparison.js'
import {daylight,tintWater} from './daylight.js'
let lightMap,waterFrame,tableFrames
import {cpuView} from './cpu-view.js'
import {compareObserved,samples,assess} from './observations.js'
import drainage from './drainage.json'
import {motion} from './motion.js'
import {pipeGeo,grid,currents,clusters,buildings,geo,raster,series} from './science.js'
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
 let ready=false,maskReady=false,photoPixels
 const maskCanvas=document.createElement('canvas');maskCanvas.width=500;maskCanvas.height=222
 const ortho=new Image()
 const toned=document.createElement('canvas')
 ortho.onload=()=>{
  toned.width=ortho.naturalWidth;toned.height=ortho.naturalHeight
  const g=toned.getContext('2d')
  g.filter='brightness(1.28) saturate(.65)'
  g.drawImage(ortho,0,0)
  $('photo').hidden=false;draw()
 }
 ortho.src='campus.jpg'
 return {domElement:canvas,setPixelRatio(){},setSize(w,h){canvas.width=w;canvas.height=h},
 render(scene,camera){
  if(!active||!ground)return
  if(cpu&&camera.isPerspectiveCamera){
   if(!photoPixels&&ortho.naturalWidth){
    const off=document.createElement('canvas')
    off.width=2048;off.height=910
    const g=off.getContext('2d')
    g.drawImage(ortho,0,0,off.width,off.height)
    photoPixels=g.getImageData(0,0,off.width,off.height)
   }
   camera.updateMatrixWorld()
   cpu.render(ctx,camera,$('photo').classList.contains('on')?photoPixels:null,interior,buf,$('buildings').classList.contains('on'),markers,$('trees').classList.contains('on'))
   return
  }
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
  ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,canvas.width,canvas.height)
  ctx.setTransform(scale,0,0,scale,canvas.width/2-camera.position.x*scale,canvas.height/2-camera.position.z*scale)
  ctx.imageSmoothingEnabled=false
  overlay.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(buf.buffer),500,222),0,0)
  ctx.save();ctx.shadowColor='#102c3944';ctx.shadowBlur=15;ctx.shadowOffsetY=4;ctx.drawImage(base,0,0);ctx.restore()
  if(ortho.naturalWidth&&$('photo').classList.contains('on')){
   ctx.imageSmoothingEnabled=true
   ctx.drawImage(toned,0,0,500,222)
   if(interior){
    if(!maskReady){
     const m=maskCanvas.getContext('2d'),img=m.createImageData(500,222)
     for(let i=0;i<111000;i++)if(!interior[i])img.data.set((i%500+Math.floor(i/500))%5===0?[196,208,216,255]:[216,226,233,255],4*i)
     m.putImageData(img,0,0);maskReady=true
    }
    ctx.drawImage(maskCanvas,0,0)
   }
   ctx.imageSmoothingEnabled=false
  }
  ctx.drawImage(overlay,0,0)
  for(const m of markers.children){
   ctx.fillStyle='#'+m.material.color.getHexString()
   ctx.beginPath();ctx.arc(m.position.x,m.position.z,3,0,2*Math.PI);ctx.fill()
   ctx.lineWidth=1/scale;ctx.strokeStyle='#243342';ctx.stroke()
  }
 }}
}
const scene=new T.Scene()
let gl,flat=false,cpu,loading3D=false
try{gl=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}
catch{
 flat=true;gl=rasterRenderer()
 for(const id of ['trees','buildings','feature'])$(id).style.display='none'
 $('layer').value='flood'

 document.querySelector('.tag').textContent='2D campus · Research model';$('orbit').title='Load 3D campus using software rendering'
}
gl.setPixelRatio(Math.min(devicePixelRatio,1.5));host.append(gl.domElement)
scene.background=new T.Color(0xecf2f7)
const sun=new T.DirectionalLight(0xfff4de,1.75);sun.position.set(-220,420,130);scene.add(sun,new T.HemisphereLight(0xffffff,0xc4d0d0,1.9))
let camera,ctrl,terrain,root,ground,sites,active,baseline,depth,probe=-1,seq=0,timer,down,dirty=true
const damp=new Uint8Array(111000)
const buf=new Uint8Array(500*222*4),tex=new T.DataTexture(buf,500,222)
tex.colorSpace=T.SRGBColorSpace;tex.needsUpdate=true
const draw=()=>{dirty=true}
if(!flat){
 sun.target.position.set(250,0,111);scene.add(sun.target);sun.position.set(30,420,241)
 gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFSoftShadowMap
 gl.shadowMap.autoUpdate=false
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
 Object.assign(sun.shadow.camera,{left:-303,right:303,bottom:-300,top:300,near:50,far:940})
 sun.shadow.camera.updateProjectionMatrix()
 sun.shadow.normalBias=.12;sun.shadow.bias=-.00012
}
function render(now=0){
 if(timer&&waves?.surface.visible&&now-lastTick>32){
  const blend=timer?Math.min(1,(now-lastFrame)*Number($('speed').value)/500):0
  waves.tick(now,blend);lastTick=now;dirty=true
 }
 if(camera&&(dirty||timer)){
  camera.updateMatrixWorld()
  effects.render(camera,now,!!timer,$('flow').classList.contains('on'),$('rainFX').classList.contains('on'),+$('opacity').value/100)
  if(timer&&camera.isPerspectiveCamera&&$('flow').classList.contains('on'))dirty=true
  if(probe>=0&&depth&&ground[probe]>-9000){
   const pt=new T.Vector3(probe%500+.5,ground[probe]-211+depth[+seek.value*111000+probe]/10000,Math.floor(probe/500)+.5).project(camera)
   $('pin').hidden=Math.abs(pt.z)>1
   $('pin').style.left=(1+pt.x)*50+'%';$('pin').style.top=(1-pt.y)*50+'%'
  }else $('pin').hidden=true
 }
 if(dirty&&camera){
 const width=camera.isOrthographicCamera?(camera.right-camera.left)/camera.zoom:2*camera.position.distanceTo(ctrl.target)*Math.tan(camera.fov*Math.PI/360)*camera.aspect
 const metres=[1,2,5,10,20,50,100,200,500].filter(n=>n*host.clientWidth/width<=110).pop()||1
 $('scale').style.width=(metres*host.clientWidth/width)+'px';$('scale').textContent=metres+' m'
 gl.render(scene,camera)
 if(flat&&cpu&&camera.isPerspectiveCamera&&$('layer').value!=='pipes')cpu.clip(effects.canvas)
 $('arrow').style.transform='rotate('+(-ctrl.getAzimuthalAngle())+'rad)';dirty=false}requestAnimationFrame(render)}
function resize(){
 let w=host.clientWidth,h=host.clientHeight;if(!w||!h)return
 gl.setSize(w,h);const aspect=w/h,half=Math.max(126,278/aspect)
 if(camera.isPerspectiveCamera)camera.aspect=aspect
 else Object.assign(camera,{left:-half*aspect,right:half*aspect,top:half,bottom:-half})
 camera.updateProjectionMatrix();draw()
}
function view(plan){
 if(flat&&!cpu)plan=true
 if(flat){
  document.querySelector('.tag').textContent=plan?'2D campus · Research model':'3D campus · Software rendering'
  $('trees').style.display=plan?'none':''
  $('buildings').style.display=plan?'none':''
  $('feature').style.display=plan?'none':''
 }
 ctrl?.dispose()
 camera=plan?new T.OrthographicCamera(-1,1,1,-1,.1,4000):new T.PerspectiveCamera(38,1,.35,4000)
 if(plan){camera.up.set(0,0,-1);camera.position.set(250,600,111)}
 else{let k=Math.max(1,1.92*host.clientHeight/host.clientWidth);camera.position.set(250+45*k,352*k,111+319*k)}
 ctrl=new OrbitControls(camera,gl.domElement);ctrl.target.set(250,3,111);ctrl.maxPolarAngle=plan?Math.PI:1.48;ctrl.enableRotate=!plan;ctrl.minDistance=4;ctrl.maxDistance=2200;ctrl.maxZoom=45;ctrl.minZoom=.45;ctrl.addEventListener('change',draw);ctrl.update();resize()
 if(flat&&active&&waves?.surface.visible)update()
 $('plan').classList.toggle('on',plan);$('orbit').classList.toggle('on',!plan)
}
let interior,domain,groups={},profileStart=-1,forecastSource='',direction,comparison,forecastText=''
const effects=motion(host,flat?null:scene)
let tips=0,basinCells=null
const guide=[
 '1 / 7   Start with the 15-minute test storm. Blue and purple mark water at least 5 cm deep. Select Watch overflow for a separate blocked-outlet demonstration.',
 '2 / 7   Choose 3D and Water surface. Drag to orbit, scroll to zoom and use Fit to reset. On a phone open Controls to reach the scenario settings.',
 '3 / 7   Drag the time slider back and press Play. Choose ¼× to inspect flow. Rain and Flow show rainfall and direction cues.',
 '4 / 7   Choose inlets, paving or storage. Find best plan checks affordable preset combinations. Compare drainage scenarios isolates the effect of outlet blockage.',
 '5 / 7   For a new storm select Custom rainfall. Try Shallow groundwater and Route through pipes, then Simulate. Open Analysis to replay any spill.',
 '6 / 7   Select a map point to read depth and its history. Analysis lists hotspots, road patches and building surroundings. Check grid sensitivity before interpreting results.',
 '7 / 7   Use Results to print, CSV for time series and Analysis for GIS files. The walkthrough explains the assumptions, calculations and limits.'
]
function tip(i){tips=i;$('guidance').hidden=i>=guide.length;$('tip').textContent=guide[i]||''}
$('tour').onclick=()=>tip(0)
$('nextTip').onclick=()=>tip(tips+1)
$('endTip').onclick=()=>tip(guide.length)
$('suggest').onclick=()=>{
 const picked=[]
 for(const row of groups.wet){
  const x=row.i%500,y=Math.floor(row.i/500)
  let best=-1
  for(let b=Math.max(0,y-8);b<=Math.min(221,y+8);b++)for(let a=Math.max(0,x-8);a<=Math.min(499,x+8);a++){
   const j=b*500+a
   if(!(eligible[j]&1)||fields.peak[j]<500||picked.some(([,i])=>Math.hypot(i%500-a,Math.floor(i/500)-b)<12))continue
   if(best<0||fields.peak[j]>fields.peak[best])best=j
  }
  if(best>=0&&picked.length<Math.floor(budget()/5))picked.push([1,best])
  if(picked.length===8)break
 }
 $('suggestion').textContent=picked.length?picked.map(([,i])=>'E '+(779681.5+i%500)+' N '+(3307271.5-Math.floor(i/500))).join(' · ')+'. Screening only. Check outlets and test the sites.':'No eligible wet cells within budget.'
}
$('basin').onclick=async()=>{
 if(basinCells){basinCells=null;$('basin').textContent='Upstream area';update();return}
 if(probe<0||!domain[1][probe]){if(slim.matches)panel(false);$('inspect').textContent='Click active ground first';return}
 const raw=Uint8Array.from(atob(drainage),c=>c.charCodeAt(0))
 const dir=new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
 const queue=[probe],seen=new Set(queue)
 for(const i of queue)for(const [j,k] of [[i+500,1],[i-1,2],[i-500,3],[i+1,4]]){
  if(Math.abs(i%500-j%500)<=1&&dir[j]===k&&!seen.has(j)){seen.add(j);queue.push(j)}
 }
 basinCells=queue;$('basin').textContent='Clear upstream area';update()
}
function toggle(id){$(id).classList.toggle('on');$(id).setAttribute('aria-pressed',$(id).classList.contains('on'));draw()}
for(const id of ['flow','rainFX'])$(id).onclick=()=>{toggle(id);update()}

$('printMap').onclick=$('print').onclick=()=>window.print()
$('aclose').onclick=()=>$('analysis').close()
$('terrainProfile').onclick=()=>{
 profileStart=-2;if(slim.matches)panel(false)
 $('inspect').textContent='Click two terrain points for a profile'
}
function trace(){
 if(!active||probe<0)return
 const c=$('hydro'),g=c.getContext('2d'),peak=fields.peak[probe]/100
 const times=[0,...active.metrics.map(x=>x.time_s)]
 g.clearRect(0,0,500,130)
 g.beginPath()
 let last=0,first=-1
 for(let k=0;k<times.length;k++){
  const v=depth[k*111000+probe]/100
  if(v>=5){last=k;if(first<0)first=k}
  g.lineTo(times[k]*500/times.at(-1),120-v*110/Math.max(1,peak))
 }
 g.lineWidth=4;g.strokeStyle='#008575';g.stroke()
 const x=times[+seek.value]*500/times.at(-1)
 g.fillStyle='#c66526';g.fillRect(x,0,3,130)
 $('history').textContent='Peak '+fmt(peak)+' cm · '+(first<0?'Below 5 cm':('First ≥5 cm at '+fmt(times[first]/60)+' min · '+(last===times.length-1?'Still wet at end':'Below again by '+fmt(times[last+1]/60)+' min')))
}
function profile(i){
 if(profileStart===-2){profileStart=i;$('inspect').textContent='Click the end of the section';return}
 const j=profileStart;profileStart=-1
 const dx=i%500-j%500,dy=Math.floor(i/500)-Math.floor(j/500),len=Math.hypot(dx,dy)
 const g=$('compare').getContext('2d'),samples=[]
 for(let k=0;k<=500;k++){
  const l=j+Math.round(dx*k/500)+500*Math.round(dy*k/500)
  samples.push([ground[l],depth[+seek.value*111000+l]/10000])
 }
 const values=samples.filter(([v])=>v>-9000)
 if(!values.length){$('inspect').textContent='No terrain on this section';return}
 const low=Math.min(...values.map(([v])=>v)),high=Math.max(...values.map(([v,h])=>v+h))
 const y=v=>410-(v-low)*370/Math.max(.01,high-low)
 g.clearRect(0,0,1000,444)
 samples.forEach(([v,h],k)=>{
  if(v< -9000)return
  g.fillStyle='#729a81';g.fillRect(k*2,y(v),2,444-y(v))
  if(h){g.fillStyle='#117ac4';g.fillRect(k*2,y(v+h),2,Math.max(1,y(v)-y(v+h)))}
 })
 $('atitle').textContent='Terrain section · '+fmt(len)+' m'
 $('explain').textContent='Start → end · elevation '+low.toFixed(2)+' to '+high.toFixed(2)+' m · vertical scale exaggerated'
 $('caption').textContent='Green ground · blue water at '+$('time').textContent+' · gaps indicate missing terrain'
 $('analysis').showModal()
}
function rank(){
 const type=$('kind').value,list=groups[type]||[]
 $('rankHint').textContent=list.length+' total · '+({wet:'Connected areas where water reached 5 cm',street:'Road sections where water reached 5 cm',building:'Greatest depth within 2 m of the outside walls'})[type]
 $('rank').replaceChildren()
 for(const [k,v] of list.slice(0,10).entries()){
  const b=document.createElement('button'),a=document.createElement('strong')
  b.append(v.id||((k+1)+'. '+fmt(type==='wet'?v.area:v.road)+' m²'))
  a.textContent=fmt(v.cm)+' cm';b.append(a)
  b.onclick=()=>{
   probe=v.i;view(true)
   ctrl.target.set(probe%500+.5,3,Math.floor(probe/500)+.5)
   camera.position.set(ctrl.target.x,600,ctrl.target.z);camera.zoom=5;ctrl.update();camera.updateProjectionMatrix()
   $('layer').value='peak';$('trace').open=true;update()
   if(slim.matches)panel(false)
  }
  $('rank').append(b)
 }
}
$('kind').onchange=rank
$('geo').onclick=()=>{
 const items=Object.entries(groups).flatMap(([type,rows])=>rows.map(r=>({...r,type})))
 if(active.summary.points?.length){
  for(const [kind,i] of active.summary.points)items.push({type:'measure',measure:({1:'inlet',2:'pavement',4:'detention'})[kind],i})
 }else for(const [name,x,y,z] of sites)if(active.summary.mask&({Inlet:1,Pavement:2,Detention:4})[name])items.push({type:'measure',measure:name,i:Math.floor(z)*500+Math.floor(x)})
 save(active.summary.name+'.geojson',new Blob([geo(items,active.summary)],{type:'application/geo+json'}))
}
$('difference').onclick=()=>save(active.summary.name+'-change-m.tif',new Blob([raster(Int32Array.from(fields.peak,(h,i)=>h-comparison[i]),domain[1],true)],{type:'image/tiff'}))
$('tiff').onclick=()=>save(active.summary.name+'-peak-m.tif',new Blob([raster(fields.peak,domain[1])],{type:'image/tiff'}))
function costEstimate(){
 if(!active||!domain)return
 const s=active.summary,inputs=['ri','rp','rt','rb'].map(id=>$(id).value)
 if(inputs.some(v=>v===''||+v<0)){ $('rupees').textContent='Enter all four estimates to compare saved options.';return }
 const [ri,rp,rt,rb]=inputs.map(Number)
 const costs=r=>{
  const placed=r.points?.length?locate(r.points,eligible,road,r.depth*100).used:null
  let total=0
  for(let i=0;i<111000;i++){
   if(r.mask&1&&(placed?placed[i]===1:domain[9][i]))total+=ri
   if(r.mask&2&&(placed?placed[i]===2:domain[10][i]))total+=rp*domain[8][i]
   if(r.mask&4&&(placed?placed[i]===4:domain[11][i]))total+=rt*r.depth*domain[1][i]
  }
  return total
 }
 const options=s.name.startsWith('run')?[baseline.summary,s]:s.name.startsWith('era')?catalog.era:catalog.design
 const best=options.map(r=>({...r,cost:costs(r)})).filter(r=>r.cost<=rb).sort((a,b)=>a.peak-b.peak||a.cost-b.cost)[0]
 const cost=costs(s),savedArea=baseline.summary.peak-s.peak
 $('rupees').textContent='Displayed plan ₹'+fmt(cost)+(cost>rb?' · over budget':'')+(savedArea>0?' · ₹'+fmt(cost/savedArea)+' per m² peak reduction':'')+'. Lowest peak within ₹'+fmt(rb)+' across available runs — '+label(best.mask)+' (₹'+fmt(best.cost)+').'
}
for(const id of ['ri','rp','rt','rb'])$(id).onchange=costEstimate
$('focus').onclick=()=>{
 const g=$('compare').getContext('2d')
 g.clearRect(0,0,1000,444)
 for(let j=0;j<2;j++){
  const tmp=document.createElement('canvas');tmp.width=500;tmp.height=222
  const image=new Uint8Array(444000)
  const vals=j?fields.peak:comparison
  paint(image,'peak',vals,ground,{peak:vals},1,0)
  for(let i=0;i<111000;i++)if(!image[i*4+3]&&domain[1][i])image.set(road[i]>32?[148,168,177,255]:[200,220,207,255],i*4)
  tmp.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(image.buffer),500),0,0)
  g.drawImage(tmp,j*500,85,496,221)
  const r=j?active.summary:baseline.summary
  g.fillStyle='#103747';g.font='bold 24px sans-serif';g.fillText((j?'Selected · ':'Reference · ')+label(r.mask),j*500+14,54)
  g.font='22px sans-serif';g.fillText(fmt(r.peak)+' m² peak · '+fmt(r.maximum*100)+' cm max',j*500+14,350)
 }
 $('atitle').textContent='Maximum water depth · '+fmt(active.summary.rate)+' mm/h'
 $('explain').textContent='North up · cell maxima across all samples · cyan 0.1–1, light blue 1–5, blue 5–15, purple ≥15 cm.'
 $('caption').textContent='Change in peak simultaneous flooded area ≥5 cm · '+fmt(active.summary.peak-baseline.summary.peak)+' m². Research scenarios only.'
 $('analysis').showModal()
}
let fieldRows=[],fitWorker=null
function endFit(){
 fitWorker?.terminate();fitWorker=null
 $('fit').disabled=false;$('stopFit').hidden=true
}
function clearFit(){
 endFit();fieldRows=[];$('fitting').hidden=true;$('fitResult').textContent='';$('fitExport').hidden=true
}
$('stopFit').onclick=()=>{endFit();$('fitResult').textContent='Stopped. The displayed result is unchanged.'}
$('fit').onclick=async()=>{
 const s=active.summary,run=active
 let worker
 try{
  const data=samples(fieldRows,active.metrics)
  const models=[{factor:1,depth}]
  worker=new Worker('rain-worker.js');fitWorker=worker
  $('fit').disabled=true;$('stopFit').hidden=false;$('fitExport').hidden=true
  for(const factor of [.5,1.5]){
   const frameData=await new Promise((resolve,reject)=>{
    worker.onerror=()=>reject(Error('Could not start comparison.'))
    worker.onmessage=({data})=>{
     if(data.error)reject(Error(data.error))
     else if(data.progress)$('fitResult').textContent=factor+'× infiltration · '+data.progress
     else resolve(new Uint16Array(data.buffer))
    }
    worker.postMessage({...s,depth:s.depth*100,infiltrationScale:factor})
   })
   if(worker!==fitWorker||active!==run)return
   models.push({factor,depth:frameData})
  }
  const result=assess(data,models)
  const {candidates,factor,original,held,count}=result
  const msg='Fit RMSE in cm · '+candidates.map(c=>c.factor+'× '+c.fit.toFixed(2)).join(' / ')+
    '. Best fit '+factor+'×. Held-out RMSE ('+count+' readings) '+original.toFixed(2)+' → '+held.toFixed(2)+' cm. '+
    (original-held>.005?'Lower error on held-out locations.':'No clear improvement on held-out locations.')+' The original map is unchanged.'
  $('fitResult').textContent=msg
  $('fitExport').hidden=false
  $('fitExport').onclick=()=>save('infiltration-check.json',new Blob([JSON.stringify({scenario:s,result,samples:data.map(d=>({...d,depths_cm:models.map(m=>m.depth[d.frame*111000+d.cell]/100)}))},null,2)],{type:'application/json'}))
 }catch(err){$('fitResult').textContent=err.message}
 finally{if(fitWorker===worker||!worker)endFit()}
}

$('template').onclick=()=>save('observations.csv',new Blob(['easting,northing,minute,depth_cm\n'],{type:'text/csv'}))
$('observed').onchange=async e=>{
 clearFit();$('scores').textContent=''
 const f=e.target.files[0],run=active
 $('errors').hidden=true
 if(!f)return
 try{
  if(f.size>500000)throw Error('Select a CSV below 500 kB.')
  const text=await f.text()
  if(run!==active)return
  const {rows,mae,rmse,bias,offset}=compareObserved(text,depth,active.metrics,domain[1])
  $('scores').textContent=rows.length+' samples · Mean absolute error '+mae.toFixed(2)+' cm · RMSE '+rmse.toFixed(2)+' cm · Bias '+bias.toFixed(2)+' cm · Largest time offset '+fmt(offset)+' s'
  fieldRows=rows
  $('fitting').hidden=!(inBrowser&&run.summary.name.startsWith('run')&&!run.summary.mask)
  $('errors').hidden=false
  $('errors').onclick=()=>save(run.summary.name+'-errors.csv',new Blob(['easting,northing,minute,depth_cm,sample_seconds,model_cm,error_cm\n'+rows.map(row=>row.join(',')).join('\n')],{type:'text/csv'}))
 }catch(err){$('scores').textContent=err.message}
}
const settingIds=['storm','rate','minutes','pattern','soil','capacity','depth','extra','budget','clog','outlet','initial','series','diameter','gradient','recovery','tail','trunk','soilModel','suction','tableCm','yieldPct','recharge','sump','outfall','momentum','dynamic']
$('saveRun').onclick=()=>{
 try{localStorage.setItem('ft-scenario4',JSON.stringify({values:settingIds.map(id=>$(id).value),points,mask:maskNow(),pipe:$('pipe').checked,shared:$('shared').checked,aquifer:$('aquifer').checked,network:$('network').checked}));$('saved').textContent='Settings saved on this device.'}catch{$('saved').textContent='Device storage unavailable.'}
}
$('recall').onclick=()=>{
 try{
  const cfg=JSON.parse(localStorage.getItem('ft-scenario4'))
  locate(cfg.points,eligible,road,15)
  settingIds.forEach((id,i)=>$(id).value=cfg.values[i]??['5','0','20',cfg.decay?'decay':'fixed','20','30','15','0','2','15','0','0'][i-15])
  $('aquifer').checked=!!cfg.aquifer;$('network').checked=!!cfg.network;$('pipe').checked=!!cfg.pipe;$('shared').checked=!!cfg.shared;soilControls();points=cfg.points;boxes.forEach(b=>b.checked=!!(cfg.mask&+b.value))
  forecastText='';$('weatherNote').textContent='Restored values are saved scenarios.';syncPoints()
  $('saved').textContent=customMode()?'Settings restored. Run comparison to compute.':'Settings restored.'
 }catch{$('saved').textContent='No usable saved settings.'}
}
$('clearRain').onclick=()=>{$('series').value='';forecastText='';$('fileRain').value='';$('weatherNote').textContent='Using manual settings.';changed()}
$('fileRain').onchange=async e=>{
 try{
 const f=e.target.files[0];if(!f||f.size>20000)throw Error('Select a CSV up to 20 kB')
 const t=await f.text();series(t);$('series').value=t;forecastText='';changed();$('weatherNote').textContent='Imported rainfall series.'
 }catch(e){$('weatherNote').textContent=e.message}
}
$('forecast').onclick=async()=>{
 $('forecast').disabled=true;$('weatherNote').textContent='Fetching forecast…'
 try{
  const r=await fetch('https://api.open-meteo.com/v1/forecast?latitude=29.863&longitude=77.899&hourly=rain&forecast_days=2&timeformat=unixtime&timezone=GMT',{signal:AbortSignal.timeout(12000)})
  if(!r.ok)throw Error()
  const {hourly}=await r.json(),now=Date.now()/1000
  const i=hourly.time.findIndex(t=>t>=now+3600)
  const vals=hourly.rain.slice(i,i+6)
  if(i<0||vals.length!==6||vals.some(v=>!Number.isFinite(v)||v<0||v>150))throw Error()
  if(job){$('weatherNote').textContent='Forecast received while solving. Request again after completion.';return}
  forecastSource='Open-Meteo · 6 h starting '+new Date((hourly.time[i]-3600)*1000).toISOString().slice(0,16)+' UTC · fetched '+new Date().toISOString().slice(0,16)+' UTC'
  forecastText=vals.map((v,k)=>(k+1)*60+','+v).join('\n')
  $('series').value=forecastText;$('weatherNote').textContent=forecastSource;changed()
 }catch{$('weatherNote').textContent='Forecast unavailable. Existing inputs retained. Use a CSV or manual storm.'}
 finally{$('forecast').disabled=false}
}

view(false);new ResizeObserver(resize).observe(host);render()
$('orbit').onclick=async()=>{
 if(flat&&!cpu){
  if(loading3D||!active)return
  stop();loading3D=true
  $('loading').textContent='Loading campus geometry…';$('loading').classList.remove('hidden')
  try{
   const model=await new GLTFLoader().loadAsync('campus.glb')
   root=model.scene
   lightMap=daylight(root,ground);cpu=cpuView(root,lightMap)
   setupFeatures()
   $('trees').classList.remove('on')
   $('trees').onclick=()=>{toggle('trees');draw()}
   $('buildings').onclick=()=>{toggle('buildings');update()}
  }catch(e){$('inspect').textContent='3D unavailable. '+e.message;return}
  finally{loading3D=false;$('loading').classList.add('hidden')}
 }
 view(false)
}
$('plan').onclick=()=>view(true);$('home').onclick=()=>view(camera.isOrthographicCamera)

const slim=matchMedia('(max-width:850px)')
function panel(open){
 $('panel').classList.toggle('hidden',!open)
 $('toggle').setAttribute('aria-expanded',String(open))
 $('present').title=open?'Hide side panel':'Show side panel'
 $('present').setAttribute('aria-label',$('present').title)
}
function section(analysis){
 $('setupTab').setAttribute('aria-pressed',String(!analysis))
 $('analysisTab').setAttribute('aria-pressed',String(analysis))
 $('setupPane').hidden=analysis
 $('analysisPane').hidden=!analysis
 document.querySelector('.scroll').scrollTop=0
}
$('setupTab').onclick=()=>section(false)
$('analysisTab').onclick=()=>section(true)
$('dismiss').onclick=()=>panel(false)
$('toggle').onclick=$('present').onclick=()=>panel($('panel').classList.contains('hidden'))
panel(!slim.matches)
slim.onchange=()=>panel(!slim.matches)
$('more').onclick=()=>{ $('layers').hidden=!$('layers').hidden;$('more').setAttribute('aria-expanded',String(!$('layers').hidden)) }
$('opacity').oninput=()=>update()
$('photo').onclick=()=>toggle('photo')
function zoom(f){
 if(camera.isOrthographicCamera)camera.zoom=Math.max(.45,Math.min(45,camera.zoom*f))
 else {
  const delta=camera.position.clone().sub(ctrl.target)
  camera.position.copy(ctrl.target).add(delta.setLength(Math.min(2200,Math.max(4,delta.length()/f))))
 }
 ctrl.update();camera.updateProjectionMatrix();draw()
}
$('plus').onclick=()=>zoom(1.4)
$('minus').onclick=()=>zoom(1/1.4)
function move(step){if(active){stop();seek.value=Number(seek.value)+step;update()}}
$('back').onclick=()=>move(-1)
$('forward').onclick=()=>move(1)
new ResizeObserver(()=>{
 if(active){timeAxis($('chart'),active);graph($('chart'),baseline,active,+seek.value)}
}).observe($('chart'))
$('chart').onpointerdown=e=>{e.currentTarget.setPointerCapture(e.pointerId);scrub(e)}
$('chart').onpointermove=e=>{if(e.currentTarget.hasPointerCapture(e.pointerId))scrub(e)}
function scrub(e){
 if(!active)return
 const fraction=e.offsetX/$('chart').clientWidth
 const times=[0,...active.metrics.map(m=>m.time_s)],target=fraction*times.at(-1)
 seek.value=times.reduce((best,t,i)=>Math.abs(t-target)<Math.abs(times[best]-target)?i:best,0)
 move(0)
}
document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]'))return
 if(e.key==='Escape'){
  $('layers').hidden=true;$('guidance').hidden=true;profileStart=-1
  if(slim.matches)panel(false)
  return
 }
 if(e.target.closest('input,select,textarea,button,summary')||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.key===' '){e.preventDefault();$('play').click()}
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();move(e.key==='ArrowLeft'?-1:1)}
})
document.addEventListener('pointerdown',e=>{if(!e.target.closest('nav')){$('layers').hidden=true;$('more').setAttribute('aria-expanded','false')}})

function shade(mesh,coverage){
 const interior=new T.DataTexture(coverage,500,222,T.RedFormat);interior.needsUpdate=true
 const mat=mesh.material.clone()
 mat.onBeforeCompile=shader=>{
 shader.uniforms.flood={value:tex};shader.uniforms.boundsMap={value:interior}
 shader.vertexShader='varying vec2 ft;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nft=position.xz/vec2(500.,222.);')
 shader.fragmentShader='uniform sampler2D boundsMap;uniform sampler2D flood; varying vec2 ft;\n'+shader.fragmentShader.replace('#include <opaque_fragment>','vec4 tint=texture2D(flood,ft); if(texture2D(boundsMap,ft).r<0.001) outgoingLight=vec3(.33,.39,.34)*(.95+.05*step(.5,fract((ft.x*500.+ft.y*222.)*.32))); outgoingLight=mix(outgoingLight,tint.rgb,tint.a);\n#include <opaque_fragment>')
 };mesh.material=mat
}
function playIcon(on){
 const el=$('play'),text=on?'Pause':'Play'
 el.title=text;el.setAttribute('aria-label',text)
 el.innerHTML='<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="'+(on?'M4 3h4v14H4zm8 0h4v14h-4z':'M4 2l13 8-13 8Z')+'"/></svg>'
}
function stop(){clearInterval(timer);timer=null;if(waves)waves.tick(performance.now(),0);draw();playIcon(false)}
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
 basinCells=null;$('basin').textContent='Upstream area';$('suggestion').textContent=''
 const custom=$('storm').value==='custom'
 $('custom').classList.toggle('hidden',!custom)
 $('runbar').hidden=!custom
 $('pending').hidden=!custom||!!customKey
 $('stamp').classList.toggle('older',!$('pending').hidden)
 $('waveReplay').hidden=custom||!inBrowser
 $('best').hidden=custom
 $('cancel').disabled=!job
 if(custom&&!customKey){if(!active)return;describe(active,baseline,true);$('loading').classList.add('hidden');++seq;stop();editor();showSites(maskNow());update();$('desc').textContent='Set the storm, choose measures and select Simulate.';return}
 stop();let id=++seq,era=$('storm').value==='era'
 if(era){let on=boxes.some(b=>b.checked);boxes.forEach(b=>b.checked=on)}
 let mask=boxes.reduce((m,b)=>m+(b.checked?+b.value:0),0)
 editor()
 let base=era?'era0':'base0',key=era?'era'+mask:mask?'plan'+mask:base
 $('loading').textContent='Loading simulation…';$('loading').classList.remove('hidden')
 if(custom){base=customKey+"0";key=customKey+mask}
 let [r,b,data,reference]=custom&&inBrowser?[computed.run,computed.base,computed.buffer,computed.reference]:await Promise.all([read(key+'.json'),read(base+'.json'),read(key+'.bin',true),inBrowser&&mask?read(base+'.bin',true):null])
 if(id!==seq)return
 active=r;baseline=b;depth=new Uint16Array(data)
 otherDepth=custom&&computed?.peer||null
 $('blockOption').disabled=!otherDepth
 $('studyNote').hidden=!otherDepth
 $('locateChange').disabled=$('pairTif').disabled=!domain
 if(otherDepth)$('pairHint').textContent=(r.summary.dynamic?'Wave model · ':'Storage model · ')+r.summary.tableCm+' cm water table · '+(r.summary.outfall?'open':'blocked')+' outlet. Overflow follows local water levels and open edges.'
 else if($('layer').value==='blockage')$('layer').value='flood'
 $('compareDrain').hidden=!inBrowser
 packedFlow=custom&&computed?.flow?new Uint8Array(computed.flow):null
 tableFrames=custom&&computed?.waterTable?new Uint8Array(computed.waterTable):null
 $('gwOption').disabled=$('gwTif').hidden=$('showGW').hidden=!tableFrames
 $('netOption').disabled=$('pipeGeo').hidden=$('showNet').hidden=!r.network
 $('underground').hidden=!tableFrames&&!r.network
 if(($('layer').value==='gw'&&!tableFrames)||($('layer').value==='pipes'&&!r.network)||$('layer').selectedOptions[0]?.disabled)$('layer').value='surface'
 clearFit();$('observed').value='';$('scores').textContent='';$('errors').hidden=true
 $('stamp').textContent=mask?'With measures':'Without measures'
 describe(r,b,false);timeAxis($('chart'),r)
 if(depth.length!==111000*(r.metrics.length+1))throw Error('Incomplete depth frames')
 let fraction=initial?.75:+seek.value/+seek.max
 seek.max=r.metrics.length;seek.value=initial?Math.max(0,1+r.metrics.findIndex(m=>m.wet_area_m2===r.summary.peak)):Math.round(fraction*r.metrics.length)
 $('desc').textContent=custom?fmt(r.summary.rate)+' mm/h for '+r.summary.duration/60+' min, then '+r.summary.recession/60+' min without rain.':era?'11 July 2026 · 1:30–2:30 am IST. Regional estimate. All measures switch together.':'15 minutes of rain on dry ground, followed by 5 minutes without rain.'
  fields=derived(depth,111000,r.metrics);quote()
 if(domain){
  $('science').hidden=false
  comparison=reference?derived(new Uint16Array(reference),111000,b.metrics).peak:fields.peak
  groups={wet:clusters(fields.peak,domain[1],domain[8]),street:clusters(fields.peak,domain[1],domain[8],true),building:buildings(fields.peak)}
  rank();costEstimate()
  $('summaryLine').textContent=fmt(r.summary.rate*r.summary.duration/3600)+' mm of rain. Water reached 5 cm near '+groups.building.length+' building footprints. Indoor flooding is unknown.'
  
 }
 $('recoveryNote').textContent=headline(r,b).pipe
 $('difference').disabled=!mask
 $('planNote').textContent=label(mask)+' · '+fmt(r.summary.peak)+' m² peak'+(mask?' · '+fmt(r.summary.peak-b.summary.peak)+' m² vs baseline':'')
 const reading=headline(r,b)
 $('peak').textContent=reading.when+' '+reading.after
 showSites(mask);update();$('loading').classList.add('hidden')
}
function recoveryText(run){
 const {peak,duration,recession}=run.summary
 if(!peak)return 'No area reached 5 cm.'
 if(!recession)return 'The run ends when rain stops.'
 const post=run.metrics.filter(m=>m.time_s>=duration)
 const last=post.findLastIndex(m=>m.wet_area_m2>peak*.1)
 const hit=post[last+1]
 if(!hit)return 'More than a tenth of the peak flooded area remained at the end.'
 return 'The flooded area fell to a tenth of its peak or less '+(hit.time_s===duration?'by rain end.':'by '+fmt((hit.time_s-duration)/60)+' min after rain.')
}
function update(){
 if(!active)return
 const k=+seek.value,m=active.metrics[k-1]||active.summary.start||{},b=baseline.metrics[k-1]||baseline.summary.start||{},t=m.time_s||0
 const frame=depth.subarray(k*111000,(k+1)*111000)

 const mode=$('layer').value,tool=toolNow()
 $('opacity').parentElement.hidden=mode==='terrain'&&!tool
 $('amount').textContent=$('opacity').value+'%'
 waves.opacity?.(+$('opacity').value/100)
 const next=k<active.metrics.length?depth.subarray((k+1)*111000,(k+2)*111000):frame
 waves.surface.visible=mode==='surface'&&!tool
 lastFrame=performance.now()
 const rate=active.summary.rate*(active.summary.pattern?(t<active.summary.duration/2?1.5:.5):1)
 const intensity=active.summary.series?.find(([end])=>end>t)?.[1]??(active.summary.pattern===2?2*active.summary.rate-rate:rate)
 direction=packedFlow?decodeFlow(packedFlow,k):domain?currents(frame,domain,active.summary,active.summary.points?.length?locate(active.summary.points,eligible,road,active.summary.depth*100).used:null):null
 const drains=[]
 const previous=active.metrics[k-2]||{}
 for(const key of Object.keys(m))if(key.startsWith('inlet_')&&m[key]>(previous[key]||0)){
  const i=Number(key.split('_')[1])
  drains.push([i%500+.5,ground[i]-211+frame[i]/10000+.15,Math.floor(i/500)+.5])
 }
 const hub=active.network?.hub
 const spill=hub!=null&&m.spill_mean_ls>0?{x:hub%500+.5,y:ground[hub]-211+frame[hub]*.0001,z:Math.floor(hub/500)+.5,rate:m.spill_mean_ls}:null
 effects.frame(direction,frame,ground,t<active.summary.duration?intensity:0,drains,mode==='pipes'&&!tool&&active.network?{...active.network,m,previous,ground}:null,waves.surface.visible,domain,spill)
 waves.frame(frame,next,t<active.summary.duration?Math.min(1,intensity/60):0,direction,spill)
 paint(buf,(mode==="roads"||mode==="flood")?"map":mode,frame,ground,fields,active.metrics.at(-1).time_s,tool,eligible,zones)
 if(!tool&&mode==='blockage'&&otherDepth){
  const deltas=blockageDelta(depth,otherDepth,active.summary.outfall,k)
  for(let i=0;i<111000;i++){
   const diff=deltas[i]
   if(Math.abs(diff)<10)continue
   const alpha=Math.min(245,140+Math.abs(diff)*.33)
   buf.set(diff>0?[225,74,20,alpha]:[0,174,187,alpha],4*i)
  }
 }
 if(!tool&&mode==='gw'&&tableFrames){
  for(let i=0;i<111000;i++){
   const code=tableFrames[k*111000+i]
   if(!code)continue
   const cm=(code-1)*2
   buf.set(cm===0?[105,33,152,230]:cm<=20?[22,88,184,217]:cm<=60?[24,175,185,200]:[194,210,174,165],i*4)
  }
 }
 if(!tool&&mode==='change'&&comparison){
  for(let i=0;i<111000;i++){
   const diff=fields.peak[i]-comparison[i]
   if(Math.abs(diff)<10)continue
   const alpha=Math.min(250,120+Math.abs(diff)*.23)
   buf.set(diff>0?[222,74,22,alpha]:[0,159,178,alpha],4*i)
  }
 }
 if(!tool&&mode==='flood')for(let i=0;i<111000;i++)if(frame[i]<500)buf[4*i+3]=0
 if(!tool&&mode==='roads')for(let i=0;i<111000;i++){
  if(road[i]<32)buf[4*i+3]=0
  else if(frame[i]<10)buf.set([108,125,132,170],i*4)
 }
 if(!tool&&mode==='contours')for(let i=0;i<111000;i++){
  if(ground[i]<-9000)continue
  for(const j of [i+1,i+500])if(ground[j]>-9000&&Math.abs(i%500-j%500)<2&&Math.floor(ground[i])!==Math.floor(ground[j]))buf.set([25,74,78,235],i*4)
 }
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
 key.innerHTML=tool?'Green · eligible　 Orange · placed':mode==='surface'?(flat?'Depth shading · ≥1 mm · click to measure':'Water surface · ≥1 mm · click to measure'):mode==='terrain'?'Source terrain':mode==='elevation'?'Ground · blue 211 m to gold 220 m':mode==='arrival'||mode==='duration'?'≥ 5 cm · blue 0 to gold '+(active.summary.duration+active.summary.recession)/60+' min':mapLegend
 if(layers[mode]&&!tool)key.textContent=layers[mode][2]
 if(!tool&&mode==='blockage')key.innerHTML='Blocked − open now · ≥1 mm <i style="background:#e14a14"></i>Deeper <i style="background:#00aebb"></i>Shallower'
 if(!tool&&mode==='gw')key.innerHTML='Water table below ground · cm <i style="background:#692198"></i>≈0 <i style="background:#1658b8"></i>2–20 <i style="background:#18afb9"></i>22–60 <i style="background:#c2d2ae"></i>60+'
 if(!tool&&mode==='pipes')key.textContent='Hypothetical pipes · teal <50% · amber 50–85% · red ≥85% · square = junction · ring = overflow'
 if(!tool&&mode==='change')key.innerHTML=active.summary.mask?'<i style="background:#009fb2"></i>Lower peak <i style="background:#de4a16"></i>Higher peak · changes ≥ 1 mm':'Choose a measure to see peak depth changes'
 if(!tool&&mode==='flood')key.innerHTML='Water depth <i style="background:#0092ff"></i>5–15 cm <i style="background:#432ec7"></i>15 cm+'
 if(!tool&&mode==='contours')key.textContent='Ground contours · 1 m interval'
 if(!tool&&mode==='roads')key.innerHTML='Road ≥50% · '+mapLegend
 if($('flow').classList.contains('on'))key.append((packedFlow?' · Simulated transfer direction':' · Estimated direction')+(drains.length?' · Orange rings = inlet uptake':''))
 if(basinCells&&!tool){
  for(const j of basinCells)buf.set([236,145,35,213],j*4)
  key.textContent='Orange · static D4 upstream footprint '+fmt(basinCells.length)+' m²'
 }
 if(waves.surface.visible){
  // Use only past samples for the wet-ground trace, including after a seek.
  damp.fill(0)
  for(let j=k-1;j>0;j--){
   const age=t-active.metrics[j-1].time_s
   if(age>=300)break
   const strength=Math.round(82*(1-age/300))
   for(let i=0;i<111000;i++)if(!damp[i]&&frame[i]<10&&depth[j*111000+i]>=10)damp[i]=strength
  }
  if(flat)waves.tick(lastFrame,0)
  else for(let i=0;i<111000;i++)if(damp[i])buf.set([16,39,41,damp[i]],4*i)
  if(damp.some(Boolean))key.append(' · dark ground = recently wet')
 }
 if(spill&&waves.surface.visible)key.append(' · Overflow '+m.spill_mean_ls.toFixed(2)+' L/s interval mean')
 if(!tool&&markers.children.length){
  const sitesKey=document.createElement('span')
  sitesKey.className='siteLabels'
  for(const [id,name,c] of [[1,'Drains','#ff722a'],[2,'Paving','#ffc800'],[4,'Storage','#cb427e']]){
   if(active.summary.mask&id)sitesKey.innerHTML+='<i style="background:'+c+'"></i>'+name
  }
  key.append(sitesKey)
 }
 const opacity=flat&&waves.surface.visible?1:+$('opacity').value/100
 for(let j=3;j<buf.length;j+=4)buf[j]=Math.round(buf[j]*opacity)
 graph($('chart'),baseline,active,k)
 tex.needsUpdate=true;draw()
 $('stage').textContent=t>=active.summary.duration?(t===active.summary.duration?'Rain ends':'After rain'):'Rain · '+fmt(intensity)+' mm/h'
 seek.setAttribute('aria-valuetext',Math.floor(t/60)+' minutes '+t%60+' seconds')
 $('time').textContent=Math.floor(t/60)+':'+String(t%60).padStart(2,'0')
 $('time').title='Minutes and seconds from the start'
  $('modelStamp').textContent=(active.summary.momentum?'Local inertia':'Diffusive wave')+(active.network?(active.summary.dynamic?' / Dynamic pipes':' / Storage pipes'):'')
 $('stats').innerHTML=[['Flooded ground',m.wet_area_m2,'m²'],['Flooded roads',m.road_m2,'m²'],['Water on ground',m.surface_m3,'m³'],['Deepest point',(m.max_depth_m||0)*100,'cm']].map(([n,x,u])=>'<div><b>'+fmt(x)+' <small>'+u+'</small></b>'+n+'</div>').join('')
  const pct=100*(m.wet_area_m2||0)/active.summary.area
 $('bar').firstElementChild.style.width=pct+'%'
 const changeNow=(m.wet_area_m2||0)-(b.wet_area_m2||0)
 $('delta').textContent=fmt(pct)+'% of modelled ground has at least 5 cm of water.'+(active.summary.mask?(changeNow?' That is '+fmt(Math.abs(changeNow))+' m² '+(changeNow<0?'less':'more')+' than without measures at this time.':' The flooded area is unchanged at this time.'):'')
 const volume=name=>fmt(m[name+'_m3']||0)
 $('gwRead').textContent=tableFrames?'Groundwater returned '+volume('seepage')+' m³ to the surface. Saturated ground covers '+fmt(k?m.saturated_m2:active.summary.tableCm===0?active.summary.area:0)+' m².':''
 $('pipeRead').textContent=active.network?'The pipes hold '+volume('pipe_storage')+' m³ and the junction holds '+volume('junction')+' m³. '+(active.summary.outfall?volume('outfall')+' m³ has left through the outlet.':'The outlet is blocked.'):''
 $('pipeType').textContent=active.network?(m.surcharge_m3>0?volume('surcharge')+' m³ has spilled onto the ground.':m.backflow_m3>0?'Water has reversed inside the pipes. No surface spill yet.':'No surface spill yet.'):''
 if(active.network&&active.summary.dynamic)$('pipeRead').textContent+=' Reverse flow totals '+volume('backflow')+' m³.'
  $('jumpSpill').hidden=!active.network||!active.metrics.some(row=>row.spill_mean_ls>0)
 $('jumpSpill').disabled=!active.metrics.some(row=>row.spill_mean_ls>0)
 $('spillRead').textContent=active.network&&m.first_spill_s>=0?'Overflow averaged '+fmt(m.spill_mean_ls)+' L/s in this interval. It first spilled '+fmt(m.first_spill_s)+' seconds into the run and reached '+fmt(m.spill_peak_ls)+' L/s.':''
 const balanceNames={initial:'Starting water',rain:'Rainfall',surface:'On the ground',infiltration:'Soaked into soil',recharge:'Groundwater recharge',groundwater_change:'Groundwater change',seepage:'Returned by seepage',boundary:'Left through edges',drain:'Entered drains',pipe_storage:'Inside pipes',junction:'In the junction',outfall:'Left through the outlet',surcharge:'Spilled onto ground',storage:'In temporary storage',release:'Released from storage',residual:'Balance discrepancy'}
 $('ledger').innerHTML=['initial','rain','surface','infiltration',...(tableFrames?['recharge','groundwater_change','seepage']:[]),'boundary','drain',...(active.network?['pipe_storage','junction','outfall','surcharge']:[]),'storage','release','residual'].map(x=>'<div><span>'+balanceNames[x]+'</span><b>'+(m[x+'_m3']||0).toFixed(3)+'</b></div>').join('')
  inspect()
}
function inspect(){
 draw()
 if(probe<0)return
 trace()
 const x=probe%500,z=Math.floor(probe/500)
 const slope=layers.slope[0][probe]
 const now=depth[+seek.value*111000+probe]/100,difference=comparison?(fields.peak[probe]-comparison[probe])/100:0
 const groundInfo=ground[probe]<-9000?'Outside the simulated ground':('<b>'+(now?now.toFixed(1)+' cm deep now':'Dry at this time')+'</b> · Peak '+(fields.peak[probe]/100).toFixed(1)+' cm'+(comparison&&active.summary.mask?'<br>'+(difference===0?'Peak depth unchanged':Math.abs(difference).toFixed(2)+' cm '+(difference<0?'shallower':'deeper')+' at peak'):'')+'<br>'+(road[probe]>=32?'Road · ':'')+'Ground '+ground[probe].toFixed(2)+' m'+(slope>=0?' · Slope '+slope.toFixed(1)+'°':''))
 $('inspect').innerHTML=groundInfo+'<br><small>E '+(779681.5+x)+' · N '+(3307271.5-z)+'</small>'
  if(otherDepth&&ground[probe]>-9000){
  const idx=+seek.value*111000+probe
  const change=(active.summary.outfall?-1:1)*(depth[idx]-otherDepth[idx])/10
  $('inspect').innerHTML+='<br>Blocked − open now '+(change>0?'+':'')+change.toFixed(1)+' mm'
 }
 const code=tableFrames?.[+seek.value*111000+probe]
 if(code)$('inspect').innerHTML+='<br>Water table ≈ '+(code-1)*2+' cm below ground'
}
host.onpointerdown=e=>down=[e.clientX,e.clientY]
host.onpointerup=e=>{
 if(!down||!active||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return
 let rect=host.getBoundingClientRect(),ray=new T.Raycaster()
 ray.setFromCamera({x:(e.clientX-rect.left)*2/rect.width-1,y:1-(e.clientY-rect.top)*2/rect.height},camera)
 if(flat&&camera.isPerspectiveCamera){
  const i=cpu.pick(e.clientX-rect.left,e.clientY-rect.top)
  if(i===-2){$('inspect').textContent='Building selected. Hide buildings in Layers to inspect the ground.';return}
  if(i>=0&&i<111000){probe=i;if(profileStart!==-1){profile(i);return}if(toolNow())place(i);inspect()}
  return
 }
 if(flat){
  const x=Math.floor(ray.ray.origin.x),y=Math.floor(ray.ray.origin.z)
  if(x>=0&&x<500&&y>=0&&y<222){probe=y*500+x;if(profileStart!==-1){profile(probe);return}if(toolNow())place(probe);inspect()}
  return
 }
 const hit=ray.intersectObject(terrain)[0]
 if(hit){probe=Math.min(221,Math.floor(hit.point.z))*500+Math.min(499,Math.floor(hit.point.x));if(profileStart!==-1){profile(probe);return}if(toolNow())place(probe);inspect()}
}
seek.oninput=()=>{stop();update()}
$('play').onclick=()=>{
 if(timer)return stop()
 if(!active)return
 if(+seek.value===+seek.max)seek.value=0
 update();playIcon(true)
 timer=setInterval(()=>{seek.value=+seek.value+1;update();if(seek.value===seek.max)stop()},500/Number($('speed').value))
}
$('speed').onchange=()=>{if(timer){stop();$('play').click()}}
function changed(){if(customMode())$('progress').textContent='';customKey='';computed=null;load().catch(fail)}
$('storm').onchange=()=>{if(!customMode())$('tool').value=0;changed()}
function soilControls(){
 $('aquiferFields').hidden=!$('aquifer').checked
 $('networkFields').hidden=!$('network').checked
 const model=$('soilModel').value
 $('trunkRow').hidden=!$('shared').checked
 $('suctionRow').hidden=model!=='green'
 $('soilNote').textContent=({fixed:'Uses the selected soil condition throughout the storm.',decay:'Capacity declines towards 25% with cumulative infiltration.',green:'Assumed suction head times initial moisture deficit. Absorption slows as the soil wets. The soil setting scales conductivity.'})[model]
}
soilControls()
$('custom').oninput=e=>{
 if(e.target.id==='network'&&e.target.checked)boxes.find(b=>+b.value===1).checked=true
 soilControls();changed()
}
async function post(url,cfg){
 let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cfg)})
 let obj=await r.json();if(!r.ok)throw Error(obj.error||'Launch with RUN.cmd');return obj
}
$('cancel').onclick=async()=>{if(cancelWorker)return cancelWorker();if(job&&!inBrowser)await post('/cancel/'+job,{})}
$('run').onclick=async()=>{
 if(fitWorker)$('stopFit').click()
 const cfg={points,budget:budget(),pattern:+$('pattern').value,soil:+$('soil').value,mask:boxes.reduce((v,b)=>v+(b.checked?+b.value:0),0)}
 for(let id of ['rate','minutes','capacity','depth','extra'])cfg[id]=Number($(id).value)
 if(inBrowser){
  if($('network').checked&&!(cfg.mask&1)){$('progress').textContent='Select Stormwater inlets to route pipe flow.';return}
  Object.assign(cfg,{momentum:$('momentum').value==='1',dynamic:$('network').checked&&$('dynamic').value==='1',aquifer:$('aquifer').checked,network:$('network').checked,
   tableCm:+$('tableCm').value,yieldPct:+$('yieldPct').value,recharge:+$('recharge').value,
   sump:+$('sump').value,outfall:+$('outfall').value,pipe:$('pipe').checked||$('network').checked,diameter:+$('diameter').value,gradient:+$('gradient').value,decay:$('soilModel').value==='decay',
   green:$('soilModel').value==='green',suction:$('soilModel').value==='green'?+$('suction').value:20,recovery:+$('recovery').value,
   tail:+$('tail').value,trunk:$('shared').checked?+$('trunk').value:null,clog:+$('clog').value,outlet:+$('outlet').value,initial:+$('initial').value})
  if($('series').value.trim()){
   try{cfg.series=series($('series').value)}catch(e){$('progress').textContent=e.message;return}
   cfg.source=$('series').value===forecastText?forecastSource:'User series'
   cfg.minutes=cfg.series.at(-1)[0]/60;cfg.pattern=0
   cfg.rate=cfg.series.reduce((v,[end,r],i)=>v+(end-(cfg.series[i-1]?.[0]||0))*r,0)/(cfg.minutes*60)
  }
 }
 if(cfg.pattern&&cfg.rate>100){$('progress').textContent='Reduce mean intensity to 100 mm/h or less for a variable storm.';return}
 let fields=[...document.querySelectorAll('#compareDrain,#returnStudy,#custom input,#custom select,#custom button:not(#cancel),#custom textarea,#saveRun,#recall,#budget,#run,#storm,#reset,#options input')]
 try{
  $('tool').value=0;update();fields.forEach(e=>e.disabled=true)
  if(inBrowser){
   for(const field of document.querySelectorAll('#custom input[type=number]')){
    if(field.closest('[hidden]')||cfg.series&&['rate','minutes'].includes(field.id))continue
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
  customKey=job;await load();$('progress').textContent='Complete · CSV available';if(slim.matches)panel(false)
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
const mapLegend=$('legend').innerHTML.replace('#184cc6','#0092ff').replace('#7829b5','#432ec7')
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
 $('cost').textContent=cost?'Plan cost · '+fmt(cost)+' of '+budget()+' credits':''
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
$('tool').onchange=()=>{if(toolNow()){if(slim.matches)panel(false);view(true);for(let k of ['trees','buildings'])if($(k).classList.contains('on'))$(k).click()}update()}
$('undo').onclick=()=>{points.pop();syncPoints()}
$('clear').onclick=()=>{points=[];$('tool').value=0;syncPoints()}
$('restore').onclick=()=>{try{const v=JSON.parse(localStorage.getItem('ft-layout'));if(!v?.length)throw Error();locate(v,eligible,road,+$('depth').value);points=v;syncPoints()}catch{$('hint').textContent='No saved layout available.'}}
$('budget').oninput=quote
$('best').onclick=()=>{
 const selected=choices().filter(x=>x.credits<=budget()).sort((a,b)=>a.peak-b.peak||a.credits-b.credits)[0]
 boxes.forEach(b=>b.checked=Boolean(selected.mask&+b.value));changed()
 document.querySelector('.scroll').scrollTop=0
 $('message').textContent=label(selected.mask)+' gave the smallest peak flooded area within this budget.'
}
$('showGW').onclick=()=>{$('layer').value='gw';$('layer').onchange()}
$('showNet').onclick=()=>{$('layer').value='pipes';$('layer').onchange()}
$('layer').onchange=()=>{basinCells=null;$('basin').textContent='Upstream area';update()}
$('close').onclick=()=>$('results').close()
$('review').onclick=()=>{
 if(!active)return
 stop()
 let a=active.summary,b=baseline.summary
 let options=a.name.startsWith('run')?[b,...(a.mask?[a]:[])]:a.name.startsWith('era')?catalog.era:catalog.design
 let range=Object.values(catalog.sensitivity)
 const title=a.name.startsWith('era')?'Regional rainfall · July 2026':(a.series?'Average rain · ':'Rain · ')+fmt(a.rate)+' mm/h'
 const h=headline(active,baseline)
 const sensitivity=a.name.startsWith('run')||a.name.startsWith('era')?'':'<details><summary>How much do the assumptions matter?</summary><p>Changing one setting at a time gave peak flooded areas from '+fmt(Math.min(...range))+' to '+fmt(Math.max(...range))+' m². These are test cases, without assigned probabilities.</p><p class="compact">'+Object.entries(catalog.sensitivity).map(([k,v])=>k+' '+fmt(v)+' m²').join(' · ')+'</p></details>'
 $('report').innerHTML='<div class="verdict"><strong>'+h.number+' '+h.unit+'</strong>'+h.story+' '+h.after+' '+h.pipe+'</div>'+
 '<h2>'+title+' · '+a.duration/60+' min</h2><p>Flooded area counts ground with at least 5 cm of water. Depth and volume can peak at different times.</p>'+
 '<div class="scrollTable"><table><thead><tr><th>Plan</th><th>Credits</th><th>Peak area (m²)</th><th>Deepest (cm)</th><th>Most water (m³)</th></tr></thead><tbody>'+
 options.map(x=>'<tr class="'+(x.name===a.name?'current':x.credits>budget()?'over':'')+'"><td>'+label(x.mask)+(x.name===a.name?' ✓':'')+'</td><td>'+fmt(x.credits)+'</td><td>'+fmt(x.peak)+'</td><td>'+fmt(x.maximum*100)+'</td><td>'+fmt(x.volume)+'</td></tr>').join('')+'</tbody></table></div>'+
 '<p class="compact">✓ Displayed plan · Amber marks alternatives over '+budget()+' credits. Costs are illustrative.</p>'+sensitivity+'<p class="warn">Simulated results. Campus observations are still needed to verify flood depths. A finer grid changed peak area by 0.38% in the 15-minute test and 169% in the one-minute pulse. These results cannot establish safe routes or design levels.</p>'
  if(a.name.startsWith('run')){
  const note=document.createElement('p')
  note.textContent=$('modelStamp').textContent+' · '+(a.source||'Custom rainfall')+' · '+(a.initial||0)+' mm initial water · '+(a.clog||0)+'% blockage · '+(a.outlet??100)+'% outflow · '+(a.green?'Green-Ampt ('+a.suction+' mm)':a.decay?'declining':'constant')+' infiltration'+(a.pipe?' · full pipe capacity '+fmt(a.pipeLimitLs)+' L/s per inlet':'')
  note.textContent+=' · '+(a.tail||0)+' mm tailwater'+(a.trunk!=null?' · '+a.trunk+' L/s shared limit':'')+' · '+recoveryText(active)
  if(a.aquifer)note.textContent+=' · water table '+a.tableCm+' cm · yield '+a.yieldPct+'% · recharge '+a.recharge+' mm/h · '+$('gwRead').textContent
  if(a.network)note.textContent+=' · hypothetical outfall '+a.outfall+' L/s · '+$('pipeRead').textContent
  const details=document.createElement('details')
  details.innerHTML='<summary>Model settings and selected time</summary>'
  details.append(note);$('report').append(details)
 }
 const tableNote=document.createElement('p')
 tableNote.className='compact'
 tableNote.textContent='Largest water balance discrepancy · '+(a.residual<.001?'under 1 litre':fmt(a.residual*1000)+' litres')+'. '+($('rupees').textContent.includes('₹')?$('rupees').textContent:'')
 $('report').append(tableNote)
 if($('scores').textContent&&!$('errors').hidden){
  const result=document.createElement('p');result.textContent='User observations · '+$('scores').textContent;$('report').append(result)
 }
 if($('fitResult').textContent&&!$('fitExport').hidden){
  const p=document.createElement('p');p.textContent=$('fitResult').textContent;$('report').append(p)
 }
 if(customMode()&&!customKey)$('report').insertAdjacentHTML('afterbegin','<p class="warn">These results are from the last completed run. Changes to your settings have not been simulated.</p>')
 $('results').showModal();$('results').scrollTop=0
}
$('manifest').onclick=()=>save(active.summary.name+'.json',new Blob([JSON.stringify({crs:'EPSG:32643',origin:[779681,3307272,211],threshold_m:.05,grid_m:1,version:'4.6',scenario:active,baseline:baseline.summary,sensitivity:catalog.sensitivity},null,2)]))
$('gwTif').onclick=()=>{
 const k=+seek.value,frame=tableFrames.subarray(k*111000,(k+1)*111000)
 const bytes=raster(Int32Array.from(frame,v=>(v-1)*200),frame,false,true)
 save('scenario-water-table-'+(active.metrics[k-1]?.time_s||0)+'s.tif',new Blob([bytes],{type:'image/tiff'}))
}
$('pipeGeo').onclick=()=>{
 const m=active.metrics[+seek.value-1]||{}
 save('hypothetical-pipes-'+(m.time_s||0)+'s.geojson',new Blob([pipeGeo(active.network,m,active.summary)],{type:'application/geo+json'}))
}
$('snapshot').onclick=()=>{
 gl.render(scene,camera)
 const image=document.createElement('canvas')
 image.width=gl.domElement.width;image.height=gl.domElement.height
 const ctx=image.getContext('2d')
 ctx.drawImage(gl.domElement,0,0)
 ctx.drawImage(effects.canvas,0,0,image.width,image.height)
 const text='FloodTwin · '+$('layer').selectedOptions[0].textContent+' · '+$('time').textContent+' · Uncalibrated scenario'
 ctx.font='14px sans-serif';ctx.fillStyle='#102f40df'
 ctx.fillRect(0,image.height-32,image.width,32)
 ctx.fillStyle='#fff';ctx.fillText(text,10,image.height-11,image.width-20)
 image.toBlob(b=>save(active.summary.name+'-'+seek.value+'.png',b))
}
function setupFeatures(){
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
}
// Map an archived pair without losing the user's current scenario or layout.
$('jumpSpill').onclick=async()=>{
 const run=active,k=active.metrics.findIndex(m=>m.spill_mean_ls>0)
 if(k<0)return
 stop()
 if(flat&&!cpu)await $('orbit').onclick()
 if(active!==run)return
 $('tool').value=0;basinCells=null;$('basin').textContent='Upstream area'
 const i=active.network.hub
 probe=-1;seek.value=k+1;$('layer').value='surface';$('speed').value='0.25'
 view(flat&&!cpu)
 ctrl.target.set(i%500+.5,ground[i]-211,Math.floor(i/500)+.5)
 if(camera.isPerspectiveCamera)camera.position.set(ctrl.target.x+4,ctrl.target.y+13,ctrl.target.z+9)
 else{camera.position.set(ctrl.target.x,600,ctrl.target.z);camera.zoom=14}
 ctrl.update();camera.updateProjectionMatrix();update()
 if(slim.matches)panel(false)
 if(+seek.value<+seek.max)$('play').click()
}
$('locateChange').onclick=()=>{
 if(!otherDepth||!domain)return
 stop()
 const spot=locateChange(depth,otherDepth,domain[1])
 if(spot.cell<0){$('pairHint').textContent='No change at the saved depth precision.';return}
 $('tool').value=0;basinCells=null;$('basin').textContent='Upstream area'
 probe=spot.cell;seek.value=spot.frame;$('layer').value='blockage'
 view(true)
 ctrl.target.set(probe%500+.5,3,Math.floor(probe/500)+.5)
 camera.position.set(ctrl.target.x,600,ctrl.target.z)
 camera.zoom=7;ctrl.update();camera.updateProjectionMatrix()
 update()
 if(slim.matches)panel(false)
}
$('pairTif').onclick=()=>{
 if(!otherDepth||!domain)return
 const k=+seek.value,s=active.summary,time=active.metrics[k-1]?.time_s||0
 const values=blockageDelta(depth,otherDepth,s.outfall,k)
 const note='FloodTwin | blocked minus open depth (m), '+time+' s, initial table '+s.tableCm+' cm, hypothetical'
 save('blocked-minus-open-'+s.tableCm+'cm-'+time+'s.tif',new Blob([raster(values,domain[1],false,false,note)],{type:'image/tiff'}))
}
let beforeStudy=null,otherDepth=null
function snapshotForm(){
 return {values:settingIds.map(id=>$(id).value),checks:['pipe','shared','network','aquifer'].map(id=>$(id).checked),
  points,zones,mask:maskNow(),customKey,computed,forecastText,forecastSource,speed:$('speed').value,weather:$('weatherNote').textContent,
  layer:$('layer').value,frame:+seek.value,progress:$('progress').textContent}
}
async function openStudy(data,peer,frame){
 if(job||fitWorker)throw Error('Finish or cancel the running calculation first.')
 stop()
 if(!beforeStudy)beforeStudy=snapshotForm()
 const s=data.run.summary
 const form={...s,momentum:+!!s.momentum,dynamic:+!!s.dynamic,storm:'custom',depth:Math.round(s.depth*100),series:'',soilModel:'green',trunk:20}
 for(const id of settingIds)$(id).value=form[id]
 for(const id of ['pipe','network','aquifer'])$(id).checked=true
 $('shared').checked=false
 $('tool').value=0;points=[];zones=new Uint8Array(111000)
 $('hint').textContent='Eight preset inlets · hypothetical branches'
 boxes.forEach(b=>b.checked=+b.value===1)
 forecastText='';$('weatherNote').textContent='Fixed test storm · no forecast'
 soilControls()
 computed={...data,peer};customKey='study'
 $('returnStudy').hidden=false
 $('layer').value='pipes'
 await load()
 seek.value=frame;update()
 $('progress').textContent='Archived simulation · edit inputs to run a new scenario.'
 if(slim.matches)panel(false)
}
$('returnStudy').onclick=async()=>{
 if(!beforeStudy||job||fitWorker)return
 stop()
 const saved=beforeStudy
 beforeStudy=null;$('returnStudy').hidden=true
 settingIds.forEach((id,i)=>$(id).value=saved.values[i])
 ;['pipe','shared','network','aquifer'].forEach((id,i)=>$(id).checked=saved.checks[i])
 boxes.forEach(b=>b.checked=!!(saved.mask&+b.value))
 ;({points,zones,customKey,computed,forecastText,forecastSource}=saved)
 $('speed').value=saved.speed;$('weatherNote').textContent=saved.weather;$('progress').textContent=saved.progress
 $('hint').textContent=points.length?points.length+' restored positions.':'Using preset sites.'
 $('tool').value=0;soilControls()
 if(customMode()&&!customKey){
  $('storm').value='design';await load();$('storm').value='custom'
 }
 await load()
 $('layer').value=saved.layer;seek.value=saved.frame;update()
}
if(inBrowser)setupComparison({read,save,launch:openStudy,canOpen:()=>{if(!active||job||fitWorker)return false;stop();return true}})

async function init(){
 if(inBrowser){
  $('subControls').hidden=false;$('weatherBox').hidden=false;$('minutes').max=360
  try{domain=await grid()}catch{$('progress').textContent='Grid unavailable'}
 }
 const [model,g,locations]=await Promise.all([flat?null:new GLTFLoader().loadAsync('campus.glb',e=>{if(e.total)$('loading').textContent='Campus · '+Math.round(100*e.loaded/e.total)+'%'}),read('ground.bin',true),read('sites.json')])
 eligible=new Uint8Array(await read('eligible.bin',true));road=new Uint8Array(await read('road.bin',true));catalog=await read('catalog.json')
 for(let [k,path,cap,title] of [['slope','slope_deg',30,'Slope · blue 0° to red 30°+'],['basins','depression_depth',.4,'Static fill depth · blue 0 to red 40+ cm'],['catchment','contributing_area',1000,'Static D4 · blue 1 to red 1,000+ m² · log']])layers[k]=[new Float32Array(await read(path+'.bin',true)),cap,title]
 ground=new Float32Array(g);sites=locations
 if(flat){
  interior=new Uint8Array(await read('interior.bin',true))
  waves={surface:{visible:false},tick(now,f){
   if(!this.surface.visible||!waterFrame)return
   const {current,next,rain,flow}=waterFrame
   tintWater(buf,current,next,f,flow,camera.isPerspectiveCamera&&$('buildings').classList.contains('on')?lightMap:null,now*.001,rain,damp)
   const a=+$('opacity').value/100
   for(let j=3;j<buf.length;j+=4)buf[j]=Math.round(buf[j]*a)
  },frame(current,next,rain,flow){waterFrame={current,next,rain,flow}}}
  await load(true)
  return
 }
 root=model.scene;scene.add(root)
 setupFeatures()
 terrain=root.getObjectByName('terrain');shade(terrain,new Uint8Array(await read("interior.bin",true)));lightMap=daylight(root,ground)
 waves=makeSurface(terrain,lightMap)
 terrain.receiveShadow=true
 root.traverse(o=>{if(o.isMesh&&/^(bldg_|Link_|Building_returns)/.test(o.name))o.castShadow=o.receiveShadow=true})
 gl.shadowMap.needsUpdate=true
 for(const key of ['trees','buildings'])$(key).onclick=()=>{toggle(key);const on=$(key).classList.contains('on');root.traverse(o=>{if(key==='trees'?o.name==='Vegetation':/^(bldg_|Link_|Building_returns)/.test(o.name))o.visible=on})
 if(key==='buildings'){waves.structures(on);gl.shadowMap.needsUpdate=true}
 draw()}
 draw();await load(true)
}
agreement(read,save)
async function spillDemo(){
 if(!active||job||fitWorker||loading3D)return
 $('guidance').hidden=true;stop()
 $('loading').textContent='Opening the blocked-outlet example…';$('loading').classList.remove('hidden')
 try{
  const {unpackCase}=await import('./comparison.js')
  const rows=await read('v46-cases.json')
  const [blocked,open]=await Promise.all([3,2].map(async i=>unpackCase(rows[i],await read('v46-case'+i+'.dat',true))))
  await openStudy(blocked,new Uint16Array(open.buffer),0)
  section(true)
  await $('jumpSpill').onclick()
 }catch(e){$('inspect').textContent='Replay unavailable. '+e.message}
 finally{$('loading').classList.add('hidden')}
}
$('demoSpill').onclick=spillDemo
for(const b of document.querySelectorAll('[data-to]'))b.onclick=()=>{
 const d=$(b.dataset.to)
 d.open=true;d.scrollIntoView({block:'start'});d.querySelector('summary').focus({preventScroll:true})
}
let replayBusy=false
async function waveDemo(){
 if(!active||job||fitWorker||loading3D||replayBusy)return
 replayBusy=true;stop()
 $('loading').textContent='Loading dynamic wave replay…';$('loading').classList.remove('hidden')
 try{
  const {unpackCase}=await import('./comparison.js')
  const [[run],rows,bytes]=await Promise.all([read('stress.json'),read('v5wave.json'),read('stress.dat',true)])
  const data=await unpackCase({run,base:rows[8].base},bytes)
  await openStudy(data,null,0)
  section(true)
  await $('jumpSpill').onclick()
 }catch(e){$('inspect').textContent='Replay unavailable. '+e.message}
 finally{replayBusy=false;$('loading').classList.add('hidden')}
}
$('waveReplay').onclick=waveDemo
$('testReplay').onclick=()=>{$('lab').close();waveDemo()}
if(inBrowser){
 $('modelChoice').hidden=$('openLab').hidden=false
 lab({read,save,launch:openStudy,section,available:()=>{if(!active||job||fitWorker||replayBusy){$('progress').textContent='Finish or cancel the current run first.';return false}stop();return true}})
}
init().then(()=>{
 $('openLab').disabled=false
 if(inBrowser&&location.hash==='#lab')$('openLab').click()
 $('demoSpill').hidden=!inBrowser
 if(inBrowser&&location.hash==='#wave')waveDemo()
 else if(inBrowser&&location.hash==='#spill')spillDemo()
 else if(inBrowser&&location.hash==='#compare')$('compareDrain').click()
 else if(location.hash==='#tour')tip(0)
}).catch(fail)
