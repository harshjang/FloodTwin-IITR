// Build the sensitivity experiment and a matched dynamic-wave replay.
const fs=require('node:fs'),assert=require('node:assert/strict'),z=require('node:zlib')
const {fork}=require('node:child_process')
const settings=[.75,1.25].flatMap(infiltrationScale=>[.85,1.15].flatMap(roughScale=>[0,15].map(outfall=>({infiltrationScale,roughScale,outfall}))))
settings.push({infiltrationScale:1,roughScale:1,outfall:0},{infiltrationScale:1,roughScale:1,outfall:15})
const cfg={rate:140,minutes:1,recovery:5,mask:1,pattern:0,soil:1,green:true,suction:20,decay:false,
 capacity:8,extra:20,depth:15,budget:200,points:[],pipe:true,network:true,clog:0,
 diameter:150,gradient:5,sump:1,initial:20,tail:0,outlet:100,trunk:null,
 aquifer:true,tableCm:1,yieldPct:15,recharge:10,source:'Hydraulics lab',dynamic:true,momentum:true}
if(process.argv[2]){
 const k=+process.argv[2],opts={...cfg,...settings[k]}
 global.self=global
 global.postMessage=r=>{if(k===8)console.log(r.progress)}
 const simulate=new Function('self',fs.readFileSync('src/rain-worker.js','utf8')+';return simulate')({})
 const grid=z.gunzipSync(fs.readFileSync('dist/domain.dat'))
 const domain=Array.from({length:13},(_,i)=>new Float64Array(grid.buffer,grid.byteOffset+111000*8*i,111000))
 const {result:run,buffer,waterTable,flow}=simulate(opts,domain,1,k>=8)
 const {result:base,buffer:reference}=k>=8?simulate(opts,domain,0,true):{}
 for(const x of [run,base].filter(Boolean)){assert(x.summary.residual<1e-5);delete x.summary.runtime}
   if(k>=8){
   const bytes=Buffer.concat([buffer,reference,waterTable,flow].map(b=>Buffer.from(b)))
   fs.writeFileSync('dist/v5wave'+k+'.dat',z.gzipSync(bytes))
  }
  const m=run.metrics.at(-1)
  console.log(k,run.summary.peak,m.surcharge_m3,m.backflow_m3,m.first_spill_s,run.summary.residual)
  if(process.send)process.send({k,run,base})

}else{
 let next=0,rows=[]
 function launch(){
  if(next>=settings.length)return
  const i=next++,p=fork(__filename,[String([8,9,0,1,2,3,4,5,6,7][i])])
  p.on('message',r=>rows[r.k]=r)
  p.on('exit',code=>{
   assert.equal(code,0)
   if(rows.filter(Boolean).length===10){
    for(let i=0;i<10;i+=2){
     if(i>=8)assert.deepEqual(rows[i].base.metrics,rows[i+1].base.metrics)
     assert.equal(rows[i].run.metrics.at(-1).outfall_m3,0)
    }
    fs.writeFileSync('dist/v5wave.json',JSON.stringify(rows))
   }else launch()
  })
 }
 for(let i=0;i<4;i++)launch()
}
