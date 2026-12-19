// Run in the frontend directory after static_build.py. No browser dependencies.
const fs=require('node:fs'),assert=require('node:assert/strict'),z=require('node:zlib')
const {fork}=require('node:child_process')
const configs=[100,1].flatMap(tableCm=>[15,0].map(outfall=>({
 rate:140,minutes:1,recovery:5,mask:1,pattern:0,soil:1,green:true,suction:20,decay:false,
 capacity:8,extra:20,depth:15,budget:200,points:[],pipe:true,network:true,clog:0,
 diameter:150,gradient:5,sump:1,outfall,initial:20,tail:0,outlet:100,trunk:null,
 aquifer:true,tableCm,yieldPct:15,recharge:10,source:'Drainage comparison'
})))
async function build(k){
 global.self=global
 global.fetch=async()=>new Response(fs.readFileSync('dist/domain.dat'))
 require('./src/rain-worker.js')
 let ret
 global.postMessage=r=>{if(!r.progress)ret=r}
 await self.onmessage({data:configs[k]})
 if(ret.error)throw Error(ret.error)
 const {run,base,waterTable,buffer,reference}=ret
 for(const x of [run,base]){
  assert(x.summary.residual<1e-5)
  delete x.summary.runtime
  assert.equal(x.metrics.length,12)
 }
 const bytes=Buffer.concat([buffer,reference,waterTable,ret.flow].map(b=>Buffer.from(b)))
 assert.equal(bytes.length,6*111000*13)
 const packed=z.gzipSync(bytes,{level:6})
 assert.deepEqual(z.gunzipSync(packed),bytes)
 fs.writeFileSync('dist/v46-case'+k+'.dat',packed)
 console.log(k,packed.length,run.summary.peak,run.metrics.at(-1).surcharge_m3,run.summary.residual)
 process.send({k,run,base})
}
if(process.argv[2])build(+process.argv[2]).catch(e=>{console.error(e);process.exitCode=1})
else {
 const rows=[]
 let next=0
 function launch(){
  if(next===configs.length)return
  const k=next++,child=fork(__filename,[String(k)])
  child.on('message',r=>rows[k]=r)
  child.on('exit',code=>{
   assert(code===0&&rows[k])
   launch()
   if(rows.filter(Boolean).length!==configs.length)return
   for(const i of [0,2]){
    assert.deepEqual(rows[i].base.metrics,rows[i+1].base.metrics)
    assert.equal(rows[i+1].run.metrics.at(-1).outfall_m3,0)
   }
   fs.writeFileSync('dist/v46-cases.json',JSON.stringify(rows))
   console.log('Paired controls match, all cases ready')
  })
 }
 launch();launch()
}
