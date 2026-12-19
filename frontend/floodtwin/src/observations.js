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
