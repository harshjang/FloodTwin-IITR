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
 console.log('Passed dry, budget and plan checks. Maximum frame difference (0.1 mm units)',delta)
}
check().catch(e=>{console.error(e);process.exitCode=1})
