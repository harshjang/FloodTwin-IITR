const assert=require('node:assert/strict'),fs=require('node:fs'),{gzipSync}=require('node:zlib')
const N=111000,db=new Float64Array(13*N)
for(const i of [501,502,503]){
 db[i]=213;db[N+i]=1;db[2*N+i]=.03;db[3*N+i]=12;db[7*N+i]=1;db[9*N+i]=1
}
db[4*N+501]=db[4*N+502]=1
global.self=global
require('./src/rain-worker.js')
async function run(cfg,campus=false){
 let result
 global.postMessage=m=>{if(!m.progress)result=m}
 global.fetch=async()=>new Response(campus?fs.readFileSync('dist/domain.dat'):gzipSync(Buffer.from(db.buffer)))
 await self.onmessage({data:{rate:0,minutes:1,pattern:0,mask:1,soil:1,capacity:8,extra:20,depth:15,budget:10000,points:[],aquifer:true,tableCm:0,yieldPct:15,recharge:10,network:true,sump:.1,outfall:0,diameter:150,gradient:5,...cfg}})
 return result
}
async function verify(){
 for(const cfg of [{yieldPct:0},{tableCm:-1},{sump:-1},{mask:0},{outfall:-1}])assert((await run(cfg)).error)
 const wet=await run({initial:100}),open=await run({initial:100,outfall:100})
 for(const r of [wet,open]){
  assert(!r.error,r.error)
  assert.equal(r.waterTable.byteLength,(r.run.metrics.length+1)*N)
  for(const m of r.run.metrics){
   assert(Math.abs(m.residual_m3)<1e-8)
   assert(Math.abs(m.drain_m3-m.pipe_storage_m3-m.junction_m3-m.outfall_m3-m.surcharge_m3)<1e-8)
  }
 }
 const last=r=>r.run.metrics.at(-1)
 assert(last(wet).surcharge_m3>0&&last(wet).outfall_m3===0)
 assert(last(open).outfall_m3>0&&last(open).surcharge_m3===0)
 const feed=await run({mask:0,network:false})
 assert(last(feed).seepage_m3>0&&last(feed).surface_m3>0)
 const deep=await run({mask:0,network:false,tableCm:100,rate:12,recharge:0})
 assert(last(deep).groundwater_change_m3>0&&last(deep).seepage_m3===0)
 console.log('Synthetic groundwater, surcharge, storage and invalid settings passed')
 const scenario=await run({initial:20,rate:140,green:true,suction:20,tableCm:1,clog:20},true)
 assert(!scenario.error,scenario.error)
 const m=last(scenario)
 console.log('Campus closed outlet test',scenario.run.network.links.length,m.surcharge_m3,m.seepage_m3,scenario.run.summary.residual)
 assert(scenario.run.summary.residual<1e-5&&m.surcharge_m3>0&&m.outfall_m3===0&&m.seepage_m3>0)
}
verify().catch(e=>{console.error(e);process.exitCode=1})
