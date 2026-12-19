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
