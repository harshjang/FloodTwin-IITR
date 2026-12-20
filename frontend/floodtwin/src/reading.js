// Text is derived from the displayed run, independently of unsimulated edits.
const whole=x=>Math.round(x).toLocaleString('en-US')
const percent=x=>x>0&&x<.05?'<0.1%':x.toFixed(1)+'%'
const area=x=>x>0&&x<1?'less than 1 m²':whole(x)+' m²'
const elapsed=t=>[t>=60?Math.floor(t/60)+' min':'',t%60?(t%60)+' sec':''].filter(Boolean).join(' ')||'0 min'
const minute=t=>Math.floor(t/60)+':'+String(Math.round(t%60)).padStart(2,'0')
export function headline(run,base){
 const a=run.summary,p=a.peak,ref=base.summary.peak
 const diff=ref-p,delta=Math.abs(diff),benefit=diff>0
 const point=[a.start||{wet_area_m2:0,time_s:0},...run.metrics].find(m=>m.wet_area_m2===p)
 const at=point?.time_s||0,end=run.metrics.at(-1)
 const time=at===0?'at the start':at>a.duration?elapsed(at-a.duration)+' after rain stopped':at===a.duration?'when rain stopped':elapsed(at)+' after rain began'
 const portion=percent(100*p/a.area)
 const scale=Math.max(p,ref,1)
 const compared=!!a.mask
 const out={title:'Peak flooding',number:portion,unit:'of modelled ground',story:'',caption:'Water at least 5 cm deep',ref:0,bar:100*p/a.area}
 if(!compared){
  out.story=p?'Flooding peaked '+time+'. Water was at least 5 cm deep across '+area(p)+'.':'Water stayed below 5 cm across the modelled ground at all saved times.'
  out.caption=p?'Flooded share at the peak':'No flooded area at the 5 cm threshold'
 }else{
  out.title='Change in peak flooding'
  out.number=ref?percent(100*delta/ref):whole(p)+' m²'
  out.unit=delta===0?'change':benefit?'less area flooded':'more area flooded'
  out.story=delta===0?'The measures leave the peak flooded area unchanged at '+area(p)+'.': 'At peak, '+area(p)+' flooded with this plan, compared with '+area(ref)+' without it.'
  out.caption='Blue with measures · Grey without'
  out.bar=100*p/scale;out.ref=100*ref/scale
 }
 out.when=p?'Flooding peaked '+time+'.':'No saved frame reached the flood threshold.'
 out.after=a.recession?(end.wet_area_m2>0?area(end.wet_area_m2)+' still had at least 5 cm of water '+elapsed(a.recession)+' after rain ended.':'At the last sample, all modelled ground was below 5 cm.'):'This run ends with the rain. It cannot show how quickly water recedes.'
 const spill=end.surcharge_m3||0
 out.pipe=run.network?(spill?'The junction returned '+spill.toFixed(2)+' m³ to the surface. The first spill was '+Math.round(end.first_spill_s)+' seconds into the run.':end.backflow_m3>0?'Water flowed back into pipes without spilling onto the ground.':'No water spilled from the junction.'):''
 return out
}
export function describe(run,base,stale){
 const h=headline(run,base)
 const el=id=>document.getElementById(id)
 el('mobileReading').textContent=stale?'Showing the last completed run.':h.number+' '+h.unit+(run.summary.mask?' at peak':' flooded at peak')+' · 5 cm or deeper'
 el('outcomeTitle').textContent=stale?'Previous result':h.title
 el('impactNumber').innerHTML=h.number+' <small>'+h.unit+'</small>'
 el('impactText').textContent=stale?'The map still shows the last run. Simulate to apply the changes.':h.story
 const bar=el('impactBar')
 bar.classList.toggle('compared',!!run.summary.mask)
 bar.querySelector('i').style.width=h.ref+'%'
 bar.querySelector('b').style.width=h.bar+'%'
 bar.hidden=stale
 el('barCaption').textContent=stale?'':h.caption
 el('baselineKey').hidden=!run.summary.mask
 return h
}
export function timeAxis(canvas,run){
 const n=run.metrics.at(-1).time_s,intervals=canvas.clientWidth<430?2:4
 document.getElementById('axis').innerHTML=Array.from({length:intervals+1},(_,i)=>'<span>'+minute(Math.round(i*n/intervals))+'</span>').join('')
}
