import fs from 'node:fs'
import assert from 'node:assert/strict'
import {pairedCSV,exposure,unpackCase,blockageDelta,locateChange} from './src/comparison.js'
import {raster} from './src/science.js'
import {fromArrayBuffer} from 'geotiff'
const rows=JSON.parse(fs.readFileSync('dist/v46-cases.json'))
const csv=pairedCSV(rows).split('\n')
assert.equal(csv.length,49)
assert(csv.every(r=>r.split(',').length===csv[0].split(',').length&&!r.includes(',,')&&!r.includes('NaN')))
assert.equal(exposure({summary:{start:{wet_area_m2:0}},metrics:[{time_s:60,wet_area_m2:10},{time_s:180,wet_area_m2:20}]}),35)
const data=await Promise.all(rows.map(row=>unpackCase(row,fs.readFileSync('dist/v46-case'+row.k+'.dat'))))
for(const i of [0,2]){
 const a=data[i],b=data[i+1]
 assert.deepEqual(new Uint16Array(a.reference),new Uint16Array(b.reference))
 const u=new Uint16Array(a.buffer),v=new Uint16Array(b.buffer)
 const mask=new Uint8Array(a.waterTable,0,111000)
 const spot=locateChange(u,v,mask)
 assert(spot.mm>=1)
 const delta=blockageDelta(u,v,15,spot.frame)
 assert.deepEqual(delta,blockageDelta(v,u,0,spot.frame))
 const tiff=await fromArrayBuffer(raster(delta,mask,false,false,'blocked minus open'))
 const img=await tiff.getImage(),[values]=await img.readRasters()
 assert(Math.abs(values[spot.cell]*1000-spot.mm)<.001)
 assert.equal(img.getGeoKeys().ProjectedCSTypeGeoKey,32643)
 assert(exposure(a.run)>0)
 console.log(a.run.summary.tableCm,spot,'CSV, paired control and signed raster passed')
}
