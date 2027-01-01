import test from 'node:test'
import assert from 'node:assert/strict'
import examples from '../src/flood/examples.json' with { type: 'json' }
import { loadExamples } from '../src/flood/loadExamples.js'
import { cellText, compareDepths, depthBand, differenceFrame, preview, summarizeDepths } from '../src/flood/depths.js'

test('small readings stay distinct from dry cells and unchanged depths', () => {
  assert.equal(cellText(0.003,false),'0.3')
  assert.equal(cellText(0.0002,false),'<0.1')
  assert.equal(cellText(0,true),'0')
  assert.equal(cellText(0.0002,true),'+<0.1')
  assert.equal(cellText(-0.0002,true),'-<0.1')
  assert.equal(cellText(-0.005,true),'-0.5')
  assert.equal(cellText(0.105,true),'+10.5')
  assert.equal(summarizeDepths([null,0,0.003],5).maxCm,0.3)
})

test('B minus A distinguishes equal wet depths from missing readings on either map', () => {
  const frame = differenceFrame(
    {minute:15,depths:[0.2,0.1,0.2,null,0]},
    {minute:15,depths:[0.1,0.2,0.2,0,null]})
  assert.equal(frame.minute,15)
  assert.deepEqual(frame.depths.map(d => cellText(d,frame.difference)),['-10','+10','0','—','—'])
  assert.deepEqual(frame.depths.map(d => depthBand(d,frame.difference).label),
    ['Shallower','Deeper','Same','No data','No data'])
})

test('comparison excludes unpaired readings from both areas and maxima', () => {
  const a = [0,0.2,null,0.9]
  const b = [0.1,0.1,0.8,null]
  assert.deepEqual(compareDepths(a,b,5), {
    stats: [{coverage:50,wetArea:25,maxCm:20},{coverage:50,wetArea:50,maxCm:10}],
    wetAreaChange:25
  })
  assert.equal(compareDepths(b,a,5).wetAreaChange,-25)
  assert.equal(compareDepths([null,0],[0,null],5).wetAreaChange,null)
  assert.equal(compareDepths([0],[0],5).wetAreaChange,0)
})

test('area and maximum use known samples only, including dry ground', () => {
  assert.deepEqual(summarizeDepths([null,0,0.02,0.35],5),{coverage:75,wetArea:50,maxCm:35})
  assert.deepEqual(summarizeDepths([0,null],2),{coverage:4,wetArea:0,maxCm:0})
  assert.deepEqual(summarizeDepths([null],5),{coverage:0,wetArea:null,maxCm:null})
})
import { width, depth, roads } from '../src/fixture.js'

const site = {width,depth}

test('depth colours separate dry, missing and wet cells at the exact band limits', () => {
  assert.equal(preview.frame.minute,30)
  assert.deepEqual([null,0,0.01,0.10,0.11,0.20,0.21].map(d => depthBand(d).label),
    ['No data','Dry','>0–10','>0–10','>10–20','>10–20','>20'])
  assert.equal(new Set(preview.frame.depths.map(d => depthBand(d).color)).size,5)
})

test('synthetic samples align with the eastern section of the main avenue', () => {
  const {cells,cellM} = loadExamples(examples,site)
  assert.equal(cells.length,32)
  assert.equal(cellM,5)
  assert.deepEqual(cells[0],{x:57.5,z:7.5})
  assert.deepEqual(cells.at(-1),{x:92.5,z:-7.5})
  assert.equal((cells[8].z+cells[16].z)/2,roads[0][1])
})

test('loading is repeatable, preserves units and distinguishes missing data from zero', () => {
  const original = structuredClone(examples)
  const result = loadExamples(examples,site)
  assert.deepEqual(result,loadExamples(examples,site))
  assert.deepEqual(examples,original)
  assert.equal(result.source,'synthetic')
  assert.equal(result.depthUnit,'m')
  assert.equal(result.scenarios.length,2)
  for (const {frames} of result.scenarios) {
    assert.deepEqual(frames.map(f => f.minute),[0,15,30])
    assert.equal(frames[0].depths[0],0)
    for (const frame of frames) {
      assert.equal(frame.depths.length,result.cells.length)
      assert.equal(frame.depths[7],null)
    }
  }
  assert.equal(result.scenarios[0].frames[2].depths[12],0.35)
  assert.equal(result.scenarios[1].frames[2].depths[12],0.08)
})

test('B minus A keeps its sign when the fixture lists B first', () => {
  const reversed = structuredClone(examples)
  reversed.scenarios.reverse()
  const {scenarios:[a,b]} = loadExamples(reversed,site)
  assert.equal(cellText(differenceFrame(a.frames[2],b.frames[2]).depths[12],true),'-27')
  assert.equal(reversed.scenarios[0].id,'example-b')
})

test('comparison requires exactly one correctly labelled example per side', () => {
  const [a,b] = examples.scenarios
  for (const scenarios of [[a],[a,b,a],[a,{...b,id:'unknown'}],[a,{...b,name:a.name}]]) {
    assert.throws(() => loadExamples({...examples,scenarios},site),/example/i)
  }
})

test('rejects misaligned grids and unsupported sources or units', () => {
  for (const changes of [{source:'model'}, {depthUnit:'cm'}, {label:''}]) {
    assert.throws(() => loadExamples({...examples,...changes},site),/labelled synthetic/)
  }
  for (const changes of [{origin:'northwest'}, {rowOrder:'north-to-south'},
    {eastM:280}, {northM:-1}, {cellM:0}, {columns:2.5}, {rows:Infinity}]) {
    const grid = {...examples.grid,...changes}
    assert.throws(() => loadExamples({...examples,grid},site),/grid/)
  }
})

test('rejects invalid depths, incomplete frames and ambiguous scenario timelines', () => {
  const check = (change,pattern) => {
    const sample = structuredClone(examples)
    change(sample)
    assert.throws(() => loadExamples(sample,site),pattern)
  }
  for (const value of [-1,NaN,Infinity,'0',false]) {
    check(d => { d.scenarios[0].frames[1][0][0] = value },/Invalid depth for example-a at 15 min/)
  }
  check(d => d.scenarios[0].frames.pop(),/Frame count/)
  check(d => d.scenarios[0].frames[0][0].pop(),/Grid shape/)
  check(d => { d.minutes[1] = 0 },/increasing/)
  check(d => { d.scenarios[1].id = d.scenarios[0].id },/unique/)
})
