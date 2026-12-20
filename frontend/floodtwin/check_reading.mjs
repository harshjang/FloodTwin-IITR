import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {headline} from './src/reading.js'
const files=JSON.parse(readFileSync('dist/loader.js','utf8').split('\n')[0].slice(12,-1))
function data(id){
 const parts=files[id+'.json'][0]
 return JSON.parse(gunzipSync(Buffer.concat(parts.map(f=>readFileSync('dist/'+f)))))
}
const base=data('base0'),plan=data('plan7')
const first=headline(base,base),change=headline(plan,base)
assert.equal(first.number,'11.4%')
assert.match(first.story,/3 min after rain stopped/)
assert.equal(change.number,'6.5%')
assert.equal(change.unit,'less area flooded')
assert.match(change.story,/8,765 m².*9,379 m²/)
assert.match(change.after,/5 min after rain ended/)
for(const key of ['era0','era7',...Array.from({length:7},(_,i)=>'plan'+(i+1))]){
 const result=headline(data(key),key.startsWith('era')?data('era0'):base)
 assert.doesNotMatch(JSON.stringify(result),/undefined|NaN|Infinity/)
}
const dry={summary:{area:500,peak:0,mask:0,duration:60},metrics:[{wet_area_m2:0,time_s:60}]}
assert.match(headline(dry,dry).story,/below 5 cm/)
assert.match(headline(dry,dry).after,/ends with the rain/)
assert.equal(headline(plan,dry).unit,'more area flooded')
assert.equal(headline(plan,plan).unit,'change')
console.log('Peak, timing, recovery, dry and adverse comparisons passed')
