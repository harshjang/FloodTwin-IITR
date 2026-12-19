import assert from 'node:assert/strict'
import fs from 'node:fs'
import {decodeFlow,traces} from './src/stream.js'
import {unpackCase} from './src/comparison.js'
const n=111000,rows=JSON.parse(fs.readFileSync('dist/v46-cases.json'))
for(const row of rows){
 const {flow,buffer}=await unpackCase(row,fs.readFileSync('dist/v46-case'+row.k+'.dat'))
 assert.equal(flow.byteLength,n*13)
 const h=new Uint16Array(buffer),bytes=new Uint8Array(flow)
 assert(bytes.some(Boolean))
 let old=0,t=0
 for(const m of row.run.metrics){
  const shares=Object.entries(m).filter(([k])=>/^spill_[0-9]+_m3$/.test(k)).map(x=>x[1])
  assert(Math.abs(shares.reduce((a,b)=>a+b,0)-m.surcharge_m3)<1e-8)
  assert(Math.abs((m.surcharge_m3-old)*1000-m.spill_mean_ls*(m.time_s-t))<1e-5)
  assert(m.excess_head_m>=0&&m.spill_peak_ls+1e-8>=m.spill_mean_ls)
  if(!old&&m.surcharge_m3)assert(m.first_spill_s>=t&&m.first_spill_s<=m.time_s)
  if(row.k%2)assert.equal(m.outfall_m3,0)
  old=m.surcharge_m3;t=m.time_s
 }
 const j=bytes.findIndex(Boolean)
 assert(h[j]>0)
}
for(const i of [0,2]){
 const [a,b]=rows.slice(i,i+2).map(r=>r.run.metrics.at(-1))
 assert(b.first_spill_s<a.first_spill_s&&b.surcharge_m3>a.surcharge_m3)
}
const bytes=new Uint8Array(n),h=new Uint16Array(n),z=new Float32Array(n)
const grid=[,,,,new Uint8Array(n).fill(1),new Uint8Array(n).fill(1)]
bytes.fill(128,501,504);h.fill(25,501,504)
const lines=()=>traces(decodeFlow(bytes,0),h,z,grid)
assert(lines()[0].points.some(p=>p[0]>3))
grid[4][501]=0;assert.equal(lines().length,0)
grid[4][501]=1;h[502]=0;assert.equal(lines().length,0)
bytes[501]=130;h[1002]=25;grid[5][501]=0
assert(lines().every(l=>l.points.every(p=>p[0]<2)))
console.log('All replays, spill accounting, onset and trace barriers passed')
