import * as T from 'three'
import assert from 'node:assert/strict'
import {cpuView} from './src/cpu-view.js'
const camera=new T.PerspectiveCamera(38,1,.35,4000)
camera.position.set(250.5,100,111.5)
camera.up.set(0,0,-1)
camera.lookAt(250.5,0,111.5)
camera.updateMatrixWorld()
const root=new T.Group()
root.position.set(250.5,0,111.5)
const terrain=new T.Mesh(new T.PlaneGeometry(100,100).rotateX(-Math.PI/2))
terrain.name='terrain'
const roof=new T.Mesh(new T.BoxGeometry(10,10,10))
roof.name='bldg_01_roof'
roof.position.y=5
root.add(terrain,roof)
const view=cpuView(root),inside=new Uint8Array(111000).fill(1),rgba=new Uint8Array(444000)
let pixel
const ctx={canvas:{width:101,height:101},createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
 resetTransform(){},putImageData({data}){pixel=Array.from(data.slice(20400,20404))}}
const draw=buildings=>view.render(ctx,camera,null,inside,rgba,buildings,{children:[]})
draw(false)
const i=111*500+250
assert.equal(view.pick(50,50),i)
rgba.set([15,26,195,255],4*i)
draw(false)
assert.deepEqual(pixel,[15,26,195,255])
draw(true)
assert.equal(view.pick(50,50),-2)
assert.notDeepEqual(pixel,[15,26,195,255])
console.log('Software projection, recolouring and occlusion passed')
