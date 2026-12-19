import {compareObserved} from './src/observations.js'
import assert from 'node:assert/strict'
const h=new Uint16Array(222000)
h[111000]=500
const header='easting,northing,minute,depth_cm\n'
const test=s=>compareObserved(header+s,h,[{time_s:30}],[1])
const r=test('779681.5,3307271.5,0,1\n779681.5,3307271.5,0.4,4')
assert.deepEqual([r.mae,r.rmse,r.bias,r.offset],[1,1,0,6])
for(const invalid of ['1,2,0,1','779681.5,3307271.5,1,4','779681.5,3307271.5,0,-1','779681.5,3307271.5,0,','779682.5,3307271.5,0,1'])assert.throws(()=>test(invalid))
console.log('Observation matching and rejection checks passed')
import {samples,assess} from './src/observations.js'
const readings=[0,25,50,75].map(x=>[779681.5+x,3307271.5,0,1,0])
assert.throws(()=>samples(readings.slice(0,3),[]))
const blocks=samples([...readings,readings[3]],[])
const model=(factor,fit,held)=>({factor,depth:Uint16Array.from({length:76},(_,i)=>i<75?fit:held)})
const score=assess(blocks,[model(1,200,100),model(.5,100,400),model(1.5,300,100)])
assert.equal(score.factor,.5)
assert.equal(score.count,2)
assert.equal(score.held,3)
assert.equal(score.original,0)
console.log('Independent block split and adverse held-out error detected')
