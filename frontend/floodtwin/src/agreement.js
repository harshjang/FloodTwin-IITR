export function agreement(read,save){
 const get=id=>document.getElementById(id)
 const box=get('audit'),canvas=get('auditMap'),ctx=canvas.getContext('2d')
 let cache,site,screen
 const colors=['#e4ebe8','#137670','#bd4e13','#694ab5']
 const f=x=>x.toLocaleString('en-US',{maximumFractionDigits:2})
 function paint(){
  const event=get('eventChoice').value,report=cache[0],data=cache[event==='pulse'?1:2],mask=cache[3]
  const info=report.stats[event],points=report.points.filter(p=>p.event===event)
  const img=ctx.createImageData(500,222)
  for(let i=0;i<data.length;i++){
   const color=data[i]?colors[data[i]]:mask[i]<-9000?'#a2b2bb':colors[0]
   const n=parseInt(color.slice(1),16)
   img.data.set([n>>16,(n>>8)&255,n&255,255],i*4)
  }
  const temp=document.createElement('canvas');temp.width=500;temp.height=222;temp.getContext('2d').putImageData(img,0,0)
  ctx.imageSmoothingEnabled=false;ctx.drawImage(temp,0,0,1000,444)
  get('auditStats').textContent='At '+info.seconds/60+' min   •   1 m grid   '+f(info.coarse_m2)+' m²    /    0.5 m grid   '+f(info.fine_m2)+' m²    /    Overlap   '+f(info.overlap*100)+'%'
  if(!points.includes(site))site=points[0]
  screen=points.map(p=>{
   let x=(p.E_m-779681)*2,y=(3307272-p.N_m)*2
   ctx.beginPath();ctx.arc(x,y,13,0,Math.PI*2);ctx.fillStyle=p===site?'#ffd44c':'white';ctx.fill();ctx.strokeStyle='#172e3f';ctx.lineWidth=2;ctx.stroke()
   ctx.fillStyle='#132b38';ctx.textAlign='center';ctx.font='bold 11px system-ui';ctx.fillText(p.id,x,y+4)
   return {x,y,p}
  })
  get('candidate').replaceChildren(...points.map(p=>new Option(p.id,p.id,false,site===p)))
  get('location').textContent='UTM 43N   '+site.E_m+' E   '+site.N_m+' N   ·   '+site.target+'.'
  get('cellDetail').textContent='Model depth in this square   '+f(site.coarse_depth_cm)+' cm at 1 m / '+f(site.fine_mean_cm)+' cm fine-grid mean. Wet area disagreement within 5 × 5 m   '+f(site.local_difference_m2)+' m².'
 }
 get('grid').onclick=async()=>{
  box.showModal()
  try{
   if(!cache)cache=await Promise.all([read('gridReport.json'),...['pulseGrid','stormGrid'].map(n=>read(n+'.bin',true).then(b=>new Uint8Array(b))),read('ground.bin',true).then(b=>new Float32Array(b))])
   paint()
  }catch(e){get('auditStats').textContent=e.message}
 }
 get('eventChoice').onchange=paint
 get('candidate').onchange=e=>{site=cache[0].points.find(p=>p.id===e.target.value);paint()}
 get('auditClose').onclick=()=>box.close()
 canvas.onclick=e=>{
  if(!screen)return
  const d=o=>Math.hypot(o.x-e.offsetX*1000/canvas.clientWidth,o.y-e.offsetY*444/canvas.clientHeight)
  const nearest=screen.reduce((a,b)=>d(a)<d(b)?a:b)
  if(d(nearest)<30){site=nearest.p;paint()}
 }
 get('fieldExport').onclick=()=>{if(cache)save('survey.geojson',new Blob([JSON.stringify({type:'FeatureCollection',features:cache[0].points.map(p=>({type:'Feature',geometry:{type:'Point',coordinates:[p.longitude,p.latitude]},properties:p}))})],{type:'application/geo+json'}))}
}
