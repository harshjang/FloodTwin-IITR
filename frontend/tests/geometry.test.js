import test from 'node:test'
import assert from 'node:assert/strict'
import site from '../src/site.json' with { type: 'json' }
import { loadGeometry, toScene, toPlan } from '../src/geometry.js'

test('local metre axes, height and site corners match the scene', () => {
  assert.deepEqual(toScene(site,0,0),[-145,0,95])
  assert.deepEqual(toScene(site,290,190),[145,0,-95])
  assert.deepEqual(toScene(site,145,95,8),[0,8,0])
  for (const [east,north] of [...site.buildings,...site.roads]) {
    assert.deepEqual(toPlan(site,...toScene(site,east,north,2.5)),[east,north,2.5])
  }
})

test('loading preserves known landmarks, road spacing and source values', () => {
  const original = structuredClone(site)
  const geometry = loadGeometry(site)
  assert.deepEqual(geometry,loadGeometry(site))
  assert.deepEqual(site,original)
  assert.equal(geometry.blocks.length,14)
  assert.equal(geometry.roads.length,7)
  assert.deepEqual(geometry.blocks[3],[-7,-52,59,19,19])
  assert.deepEqual(geometry.roads[0],[0,0,290,12])
  assert.equal(geometry.roads[2][0]-geometry.roads[1][0],98)
  for (const [x,z,w,d] of geometry.blocks) {
    for (const [rx,rz,rw,rd] of geometry.roads) {
      assert.ok(Math.abs(x-rx)>=(w+rw)/2 || Math.abs(z-rz)>=(d+rd)/2)
    }
  }
})

test('rejects unsupported sources, units and invalid geometry', () => {
  for (const changes of [
    {source:'survey'}, {units:'ft'}, {width:0}, {depth:Infinity}, {roads:[]},
    {buildings:[[0,0,10,10,4]]}, {buildings:[[20,20,10,10,-1]]},
    {roads:[[100,NaN,2,4]]}, {roads:[[1,2,3]]}
  ]) assert.throws(() => loadGeometry({...site,...changes}))
})
