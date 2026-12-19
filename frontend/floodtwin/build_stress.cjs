const fs=require('node:fs'),z=require('node:zlib'),assert=require('node:assert/strict')
const parent=require('./dist/v5wave.json')[8],s=parent.run.summary
const grid=z.gunzipSync(fs.readFileSync('dist/domain.dat'))
const domain=Array.from({length:13},(_,i)=>new Float64Array(grid.buffer,grid.byteOffset+111000*8*i,111000))
global.postMessage=()=>{}
const simulate=new Function('self',fs.readFileSync('src/rain-worker.js','utf8')+';return simulate')({})
const rows=[]
for(const opt of [{gradient:20,capacity:20},{momentum:false},{dynamic:false}]){
 const cfg={...s,depth:15,...opt}
 const {result:run,buffer,waterTable,flow}=simulate(cfg,domain,1,!!opt.gradient)
 delete run.summary.runtime
 assert(run.summary.residual<1e-5)
 const m=run.metrics.at(-1)
 console.log(opt,m.surcharge_m3,m.first_spill_s,m.backflow_m3,run.summary.peak)
 rows.push(run)
 if(opt.gradient){
  const raw=z.gunzipSync(fs.readFileSync('dist/v5wave8.dat'))
  const bytes=Buffer.concat([Buffer.from(buffer),raw.subarray(buffer.byteLength,2*buffer.byteLength),Buffer.from(waterTable),Buffer.from(flow)])
  fs.writeFileSync('dist/stress.dat',z.gzipSync(bytes))
 }
}
fs.writeFileSync('dist/stress.json',JSON.stringify(rows))
