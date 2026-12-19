import {unpackCase} from './src/comparison.js'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const read=f=>fs.readFileSync('dist/'+f)
const rows=JSON.parse(read('v5wave.json')),extra=JSON.parse(read('stress.json'))
assert.equal(rows.length,10)
assert.equal(extra.length,3)
assert.equal(new Set(rows.slice(0,8).map(({run:{summary:s}})=>[s.infiltrationScale,s.roughScale,s.outfall].join('/'))).size,8)
for(const run of [...rows.map(r=>r.run),...extra]){
 const s=run.summary
 assert(s.residual<1e-5&&s.mask===1&&s.network&&s.aquifer)
 let prev=0
 for(const m of run.metrics){
  assert(Object.values(m).every(Number.isFinite))
  if(!s.outfall)assert.equal(m.outfall_m3,0)
  assert(Math.abs(m.drain_m3-m.junction_m3-m.pipe_storage_m3-m.outfall_m3-m.surcharge_m3)<1e-6)
  if(s.dynamic){
   assert(m.backflow_m3>=prev)
   prev=m.backflow_m3
   assert(run.network.links.every(l=>Number.isFinite(m['branch_'+l.i+'_ls'])))
  }
 }
}
assert(extra[0].metrics.at(-1).surcharge_m3>0)
assert(extra[0].metrics.at(-1).first_spill_s>0)
for(const [row,file] of [[rows[8],'v5wave8'],[rows[9],'v5wave9'],[{run:extra[0],base:rows[8].base},'stress']]){
 const data=await unpackCase(row,read(file+'.dat'))
 assert.equal(data.buffer.byteLength,2*111000*13)
 assert(new Uint8Array(data.flow).some(Boolean))
 assert(new Uint16Array(data.buffer).slice(-111000).some(h=>h>500))
}
console.log('13 scenarios, 8 factorial combinations and three map archives passed')
