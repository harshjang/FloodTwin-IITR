import {unpackCase} from './comparison.js'
const $=id=>document.getElementById(id)
const show=(n,d=3)=>n.toLocaleString('en-US',{maximumFractionDigits:d})
const cell=r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>'
const last=r=>r.run.metrics.at(-1)
const colours=['#006754','#bf4d25','#006754','#bf4d25']
const compact=v=>v===0?'0':Math.abs(v)<.001?v.toExponential(2):show(v,6)
export function lab({read,save,launch,section,available}){
 let rows,ref,checks,stress,mode=0,loading=false
 const tabs=['pair','unc','bench']
 function render(){
  const pairs=[rows[9],rows[8],ref[2],ref[3]]
  const blocked=last(pairs[1]),simple=last(pairs[3])
  $('labReading').textContent='In the wave model, '+show(blocked.backflow_m3,2)+' m³ flowed back into the pipes. '+(blocked.surcharge_m3?show(blocked.surcharge_m3,2)+' m³ spilled onto the ground.':'No water spilled onto the ground.')+' The reference model estimated '+show(simple.surcharge_m3,2)+' m³ of overflow under the same storm.'
  const entry=r=>show(r.summary.peak,1)+' m² / '+show(r.metrics.at(-1).surcharge_m3)+' m³'
  $('factorRows').innerHTML=cell(['Diffusive',entry(ref[3].run),entry(stress[1])])+cell(['Local inertia',entry(stress[2]),entry(rows[8].run)])
  const key=$('labMetric').value
  const high=Math.max(.01,...pairs.flatMap(r=>r.run.metrics.map(m=>m[key])))
  let svg='<svg viewBox="0 0 680 187" role="img" aria-label="'+$('labMetric').selectedOptions[0].text+' over six minutes">'
  for(let i=0;i<=3;i++){
   const y=15+i*41
   svg+='<path d="M74 '+y+'H656" stroke="#d2ded9"/><text x="67" y="'+(y+4)+'" text-anchor="end">'+show(high*(3-i)/3,2)+'</text>'
  }
  for(let i=0;i<=6;i++)svg+='<text x="'+(74+i*97)+'" y="158" text-anchor="middle">'+i+'m</text>'
  svg+='<rect x="74" y="15" height="123" width="97" fill="#006754" opacity=".06"/>'
  $('pairRows').innerHTML=pairs.map((r,i)=>{
   const m=last(r),s=r.run.summary
   const pts=[s.start,...r.run.metrics].map(x=>[74+(x.time_s||0)*582/360,138-123*(x[key]||0)/high].join(','))
   svg+='<polyline points="'+pts.join(' ')+'" stroke="'+colours[i]+'" stroke-width="2.4" fill="none" '+(i>1?'stroke-dasharray="5 5"':'')+'/>'
   return cell(['<span style="color:'+colours[i]+'">'+(i>1?'┄ Reference':'━ Wave')+'</span>',s.outfall?'15 L/s':'Blocked',show(s.peak,1)+' m²',show(m.surcharge_m3)+' m³',i>1?'—':show(m.backflow_m3)+' m³'])
  }).join('')
  $('labPlot').innerHTML=svg+'<text x="74" y="182">Green · open　　　 Rust · blocked　　　 Solid · wave　　　 Dashed · reference</text></svg>'
  const sel=$('uncMetric'),out=sel.value,all=rows.slice(0,8)
  const value=r=>out==='peak'?r.run.summary.peak:last(r)[out]
  const vs=all.map(value),lo=Math.min(...vs),hi=Math.max(...vs)
  $('rangeLab').innerHTML='<small>Minimum → maximum</small><strong>'+show(lo)+' – '+show(hi)+' '+(out==='peak'?'m²':'m³')+'</strong>'
  $('effectsLab').innerHTML=[['infiltrationScale','Infiltration ×0.75 → 1.25'],['roughScale','Roughness ×0.85 → 1.15'],['outfall','Outfall 0 → 15 L/s']].map(([k,l])=>{
   const min=Math.min(...all.map(r=>r.run.summary[k]))
   const diff=all.reduce((v,r)=>v+(r.run.summary[k]===min?-1:1)*value(r),0)/4
   return '<div class="effect"><span>'+l+'</span><i><b style="width:'+100*Math.abs(diff)/(hi-lo||1)+'%;background:'+(diff>0?colours[1]:colours[0])+'"></b></i><strong>'+(diff>0?'+':'')+show(diff)+'</strong></div>'
  }).join('')
  $('uncName').textContent=sel.selectedOptions[0].text
  $('uncRows').innerHTML=all.map(r=>{const s=r.run.summary;return cell([s.infiltrationScale+'×',s.roughScale+'×',s.outfall,show(value(r))])}).join('')
  $('benchTitle').textContent=checks.filter(t=>Math.abs(t.value-t.target)<=t.tolerance).length+' of '+checks.length+' checks passed'
  $('benchRows').innerHTML=checks.map(t=>cell([t.name,compact(t.value),compact(t.target),compact(Math.abs(t.value-t.target)),compact(t.tolerance),t.unit])).join('')
  $('resLab').textContent='Largest water-balance residual across ten wave scenarios was '+compact(Math.max(...rows.map(r=>r.run.summary.residual)))+' m³.'
  $('labCSV').onclick=()=>{
   const table=$(tabs[mode]+'Panel').querySelector('table')
   const lines=Array.from(table.rows,r=>Array.from(r.cells,c=>c.innerText.replaceAll(',','')))
   if(mode!==2){
    const keys=['time_s','wet_area_m2','junction_m3','pipe_storage_m3','drain_m3','surcharge_m3','backflow_m3','seepage_m3','residual_m3']
    if(!mode)lines.push([],...Array.from($('factorRows').closest('table').rows,r=>Array.from(r.cells,c=>c.textContent.replaceAll(',',''))))
    lines.push([],['routing','infiltration_factor','roughness_factor','outfall_ls',...keys])
    for(const {run:{summary:s,metrics}} of mode?all:pairs)for(const m of metrics)lines.push([s.dynamic?'wave':'reference',s.infiltrationScale??1,s.roughScale??1,s.outfall,...keys.map(k=>m[k]??'')])
   }
   save(tabs[mode]+'.csv',new Blob([lines.map(r=>r.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\n')],{type:'text/csv'}))
  }
 }
 function tab(i){
  mode=i
  tabs.forEach((name,k)=>{$(name+'Lab').setAttribute('aria-pressed',i===k);$(name+'Panel').hidden=i!==k})
  $('experiment').hidden=i===2
 }
 tabs.forEach((name,k)=>$(name+'Lab').onclick=()=>tab(k))
 $('labClose').onclick=()=>$('lab').close()
 $('labMetric').onchange=$('uncMetric').onchange=render
 $('openLab').onclick=async()=>{
  if(!available())return
  $('lab').showModal()
  if(loading||rows)return
  loading=true;$('labStatus').textContent='Reading the ten wave runs…'
  try{
   ;[rows,ref,checks,stress]=await Promise.all(['v5wave.json','v46-cases.json','bench.json','stress.json'].map(x=>read(x)))
   render();$('labStatus').textContent='';$('labContent').hidden=false
  }catch(e){rows=null;$('labStatus').textContent=e.message}finally{loading=false}
 }
 for(const [i,id] of [[8,'mapBlocked'],[9,'mapOpen']])$(id).onclick=async()=>{
  if(loading)return
  loading=true;$('labStatus').textContent='Loading both outlet maps…'
  try{
   const [data,other]=await Promise.all([i,i^1].map(async k=>unpackCase(rows[k],await read('v5wave'+k+'.dat',true))))
   await launch(data,new Uint16Array(other.buffer),12)
   section(true);$('labStatus').textContent='';$('lab').close()
  }catch(e){$('labStatus').textContent=e.message}finally{loading=false}
 }
}
