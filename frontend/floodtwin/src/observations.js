// Observations are matched to an active cell and the closest saved time, never extrapolated.
export function compareObserved(text,depth,metrics,area){
 const lines=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/)
 if(lines.shift()?.trim().toLowerCase()!=='easting,northing,minute,depth_cm')throw Error('Use the template header and comma-separated values.')
 if(!lines.length||lines.length>5000)throw Error('Provide 1 to 5,000 observations.')
 const times=[0,...metrics.map(m=>m.time_s)]
 const rows=[]
 let sum=0,sq=0,abs=0,offset=0
 for(const [k,line] of lines.entries()){
  const col=line.split(',').map(v=>v.trim())
  const [e,n,min,cm]=col.map(Number)
  const x=Math.floor(e-779681),y=Math.floor(3307272-n),i=x+y*500
  if(col.length!==4||col.some(v=>!v||!Number.isFinite(Number(v)))||min<0||min*60>times.at(-1)||cm<0||cm>10000)throw Error('Check time or depth on line '+(k+2)+'.')
  if(x<0||x>=500||y<0||y>=222||!(area[i]>0))throw Error('Line '+(k+2)+' is outside the active grid. Check UTM zone 43N.')
  const j=times.reduce((best,t,index)=>Math.abs(t-60*min)<Math.abs(times[best]-60*min)?index:best,0)
  const model=depth[j*111000+i]/100,diff=model-cm
  offset=Math.max(offset,Math.abs(times[j]-min*60))
  sum+=diff;sq+=diff*diff;abs+=Math.abs(diff)
  rows.push([e,n,min,cm,times[j],model,+diff.toFixed(4)])
 }
 return {rows,mae:abs/rows.length,rmse:Math.sqrt(sq/rows.length),bias:sum/rows.length,offset}
}

// Hold out whole spatial blocks, including every observation time in each block.
// The untouched 1x case wins ties. No test error participates in model selection.
export function samples(rows,metrics){
 const times=new Map([[0,0],...metrics.map((m,i)=>[m.time_s,i+1])])
 const data=rows.map(([e,n,,cm,t])=>{
  const x=Math.floor(e-779681),z=Math.floor(3307272-n)
  return {cell:z*500+x,block:Math.floor(x/25)+20*Math.floor(z/25),frame:times.get(t),cm}
 })
 const blocks=[...new Set(data.map(d=>d.block))].sort((a,b)=>a-b)
 if(blocks.length<4)throw Error('Use at least four distinct 25 m grid blocks for this check.')
 const holdout=new Set(blocks.filter((_,i)=>i%4===3))
 return data.map(d=>({...d,test:holdout.has(d.block)}))
}
export function assess(data,models){
 const score=(model,test)=>{
  const subset=data.filter(d=>d.test===test)
  return Math.sqrt(subset.reduce((sum,d)=>sum+(model[d.frame*111000+d.cell]/100-d.cm)**2,0)/subset.length)
 }
 const candidates=models.map(({factor,depth})=>({factor,fit:score(depth,false)}))
 const best=candidates.reduce((a,b)=>b.fit<a.fit?b:a)
 return {candidates,factor:best.factor,original:score(models[0].depth,true),
  held:score(models[candidates.indexOf(best)].depth,true),count:data.filter(d=>d.test).length}
}
