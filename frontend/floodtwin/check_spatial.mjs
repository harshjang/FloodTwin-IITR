import {series,geo,raster,clusters,buildings,currents} from './src/science.js'
import fs from 'node:fs'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
const bytes=gunzipSync(fs.readFileSync('dist/domain.dat'))
const d=Array.from({length:13},(_,i)=>new Float64Array(bytes.buffer,bytes.byteOffset+i*888000,111000))
const water=new Uint16Array(fs.readFileSync('web/base0.bin').buffer),peak=new Uint16Array(111000)
for(let i=0;i<water.length;i++)peak[i%111000]=Math.max(water[i],peak[i%111000])
assert.deepEqual(series('minutes,mm/h\n2,10\n4,30'),[[120,10],[240,30]])
assert.throws(()=>series('1,20\n1,30'))
assert.throws(()=>series('1,151'))
const flow=currents(water.slice(3330000,3441000),d,{mask:0})
assert(flow.every(Number.isFinite)&&flow.some(v=>v!==0))
assert(!currents(new Uint16Array(111000),d,{mask:0}).some(Boolean))
const wet=clusters(peak,d[1],d[8])
assert(wet.length>0&&buildings(peak).length>0)
const [lon,lat]=JSON.parse(geo(wet,{name:'base0',rate:60})).features[0].geometry.coordinates
assert(lon>77.88&&lon<77.92&&lat>29.85&&lat<29.88)
fs.writeFileSync('results/browser-peak.tif',new Uint8Array(raster(peak,d[1])))
console.log({lon,lat,clusters:wet.length,buildings:buildings(peak).length})
import {fromArrayBuffer} from 'geotiff'
async function changes(){
 const delta=new Int32Array(111000),mask=new Uint8Array(111000)
 delta.set([-1250,750,0]);mask.set([1,1,1])
 const tiff=await fromArrayBuffer(raster(delta,mask,true))
 const image=await tiff.getImage()
 assert.equal(image.getGeoKeys().ProjectedCSTypeGeoKey,32643)
 const [values]=await image.readRasters()
 assert.equal(values[0],-.125)
 assert(Math.abs(values[1]-.075)<1e-6)
 assert.equal(values[2],0)
 assert.equal(values[3],-9999)
 console.log('Signed GeoTIFF round trip passed')
}
changes().catch(e=>{console.error(e);process.exitCode=1})
import {pipeGeo} from './src/science.js'
const pipeTest=JSON.parse(pipeGeo({hub:501,links:[{i:501,length:5,capacity:1},{i:502,length:5,capacity:1}]},{fill_502_pct:55},{diameter:150}))
assert.equal(pipeTest.features[1].properties.fill_pct,55)
assert.deepEqual(pipeTest.features[1].geometry.coordinates[1],pipeTest.features[2].geometry.coordinates)
assert(pipeTest.features.every(f=>f.properties.hypothetical))
const wt=new Uint8Array(111000)
wt.set([0,1,11])
fromArrayBuffer(raster(Int32Array.from(wt,v=>(v-1)*200),wt,false,true)).then(async t=>{
 const im=await t.getImage(),[values]=await im.readRasters()
 assert(values[0]===-9999&&values[1]===0&&Math.abs(values[2]-.2)<1e-6)
 console.log('Water table and pipe GIS exports passed')
}).catch(e=>{console.error(e);process.exitCode=1})
