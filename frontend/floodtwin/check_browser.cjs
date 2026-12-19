// Run after static_build.py with Node 20+ and Python model dependencies.
const fs=require('node:fs'),assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
fs.mkdirSync('results',{recursive:true})
execFileSync(process.env.PYTHON||'python',['-c',"from model import run;run('workerCheck7',duration=60,mask=7,pattern=1)"])
global.self=global
global.fetch=async()=>new Response(fs.readFileSync('dist/domain.dat'))
require('./dist/rain-worker.js')
async function test(cfg){
 let output
 global.postMessage=m=>{if(!m.progress)output=m}
 await self.onmessage({data:{rate:60,minutes:1,pattern:1,soil:1,mask:7,depth:15,capacity:8,extra:20,budget:10000,points:[],...cfg}})
 return output
}
async function check(){
 const m=await test({})
 assert(!m.error,m.error)
 const ref=JSON.parse(fs.readFileSync('web/workerCheck7.json'))
 const frames=fs.readFileSync('web/workerCheck7.bin')
 assert.equal(m.buffer.byteLength,frames.length)
 const data=new Uint16Array(m.buffer)
 let delta=0
 for(let i=0;i<data.length;i++)delta=Math.max(delta,Math.abs(data[i]-frames.readUInt16LE(2*i)))
 assert(delta<=1)
 assert.equal(m.run.metrics.length,ref.metrics.length)
 for(const [i,row] of ref.metrics.entries())for(const k in row){
  assert(Math.abs(m.run.metrics[i][k]-row[k])<.001,k+' at '+i)
 }
 assert.equal((await test({budget:0})).error,'Insufficient budget')
 const dry=await test({rate:0,mask:0})
 assert.equal(dry.run.summary.maximum,0)
 assert.equal(dry.run.summary.residual,0)
 const limited=await test({pattern:0,mask:1,initial:1,clog:100,outlet:0,decay:true,series:[[60,60]]})
 assert(!limited.error,limited.error)
 const row=limited.run.metrics.at(-1)
 assert.equal(row.boundary_m3,0)
 assert.equal(row.drain_m3,0)
 assert(Math.abs(row.residual_m3)<1e-5&&row.initial_m3>0)
 assert(Math.abs(row.rain_m3-ref.metrics.at(-1).rain_m3)<1e-4)
 assert.deepEqual(limited.buffer,limited.reference)
 const pipe=await test({mask:1,diameter:50,gradient:1,pipe:true})
 assert(!pipe.error,pipe.error)
 const end=pipe.run.metrics.at(-1)
 const total=Object.keys(end).filter(k=>k.startsWith('inlet_')).reduce((sum,k)=>sum+end[k],0)
 assert(total>0&&Math.abs(total-end.drain_m3)<1e-7)
 assert(total<=pipe.run.summary.pipeLimitLs*8*360/1000)
 const low=await test({mask:0,infiltrationScale:.5})
 const high=await test({mask:0,infiltrationScale:1.5})
 const a=low.run.metrics.at(-1),b=high.run.metrics.at(-1)
 assert.equal(a.rain_m3,b.rain_m3)
 assert(a.infiltration_m3 < b.infiltration_m3)
 assert([a,b].every(x=>Math.abs(x.residual_m3)<1e-5))
 for(const cfg of [{tail:-1},{recovery:90},{trunk:-1},{green:true,decay:true}])assert((await test(cfg)).error)
 const trial=await test({mask:1,pipe:true,green:true,suction:20,tail:500,trunk:.5,initial:10,recovery:15})
 assert(!trial.error,trial.error)
 const series=trial.run.metrics
 assert.equal(series.at(-1).time_s,960)
 assert(series[0].drain_m3>0&&series[0].infiltration_m3>0)
 let last=0,t=0
 for(const row of series){
  assert(Math.abs(row.residual_m3)<1e-5)
  assert(row.drain_m3-last<=.0005*(row.time_s-t)+1e-9)
  if(row.max_depth_m<.4&&t===0)assert.equal(row.boundary_m3,0)
  t=row.time_s;last=row.drain_m3
 }
 console.log('Infiltration, tailwater, shared discharge and recession checks passed')
 console.log('Passed dry, budget and plan checks. Maximum frame difference (0.1 mm units)',delta)
}
check().catch(e=>{console.error(e);process.exitCode=1})
