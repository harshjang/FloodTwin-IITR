const $=id=>document.getElementById(id)
export function graph(canvas,baseline,current,index){
 let ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height
 ctx.clearRect(0,0,w,h)
 let max=Math.max(1,baseline.summary.peak,current.summary.peak)
 for(let r of [baseline,current]){
  ctx.beginPath();ctx.moveTo(0,h-5-(h-11)*(r.summary.start?.wet_area_m2||0)/max)
  r.metrics.forEach((m,i)=>ctx.lineTo(m.time_s*w/r.metrics.at(-1).time_s,h-5-(h-11)*m.wet_area_m2/max))
  ctx.lineWidth=r===current?4:8;ctx.strokeStyle=r===current?'#00725f':'#a1b2bd';ctx.stroke()
  if(r===current){ctx.lineTo(w,h);ctx.lineTo(0,h);ctx.fillStyle='#00846914';ctx.fill()}
 }
 let x=(current.metrics[index-1]?.time_s||0)*w/current.metrics.at(-1).time_s;ctx.fillStyle='#123749';ctx.fillRect(x-2,0,4,h)
}
export function derived(depth,n,metrics){
 const peak=depth.slice(0,n),arrival=new Uint16Array(n),duration=new Uint16Array(n)
 for(let j=0;j<n;j++)if(peak[j]>=500)arrival[j]=1
 for(let k=1;k<=metrics.length;k++){
  const end=metrics[k-1].time_s,span=end-(metrics[k-2]?.time_s||0)
  for(let j=0;j<n;j++){
   const v=depth[k*n+j]
   if(v>peak[j])peak[j]=v
   if(v>=500){if(!arrival[j])arrival[j]=end;duration[j]+=span}
  }
 }
 return {peak,arrival,duration}
}
export function locate(points,eligible,road,depth,capacity){
 let used=new Uint8Array(111000),cost=0
 for(let [kind,i] of points){
  if(!(eligible[i]&kind))throw Error('Choose a green cell inside an eligible zone.')
  let r=kind===1?0:kind===2?12:6,x=i%500,y=Math.floor(i/500)
  for(let a=Math.max(0,y-r);a<=Math.min(221,y+r);a++)for(let b=Math.max(0,x-r);b<=Math.min(499,x+r);b++){
   let j=a*500+b
   if((x-b)**2+(y-a)**2>r*r||!(eligible[j]&kind))continue
   if(used[j])throw Error('Sites overlap. Choose a different location.')
   used[j]=kind
   cost+=kind===1?5:kind===2?.05*road[j]/64:2*depth/100
  }
 }
 return {used,cost}
}
export function paint(buf,mode,frame,ground,fields,steps,tool,eligible,zones){
 const colors=[[117,228,238,150],[29,164,239,194],[24,76,198,224],[120,41,181,238]]
 buf.fill(0)
 for(let i=0;i<frame.length;i++){
  if(ground[i]<-9000)continue
  if(tool&&zones[i]){buf.set([255,130,12,245],4*i);continue}
  if(tool&&(eligible[i]&tool)){buf.set([32,196,120,165],4*i);continue}
  const v=mode==='peak'?fields.peak[i]:frame[i]
  if((mode==='map'||mode==='peak')&&v>=10)buf.set(colors[v<100?0:v<500?1:v<1500?2:3],4*i)
  if(mode==='arrival'||mode==='duration'||mode==='elevation'){
   const h=mode==='elevation'?(ground[i]-211)/9:fields[mode][i]/steps
   if(h>0)buf.set([Math.min(255,35+220*h),Math.min(255,130+70*h),Math.max(0,210-150*h),223],4*i)
  }
 }
}
export const label=mask=>['Baseline','Inlets','Pavement','Inlets + pavement','Detention','Inlets + detention','Pavement + detention','All measures'][mask]
export function save(name,blob){
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
