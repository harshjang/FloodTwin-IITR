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
import {daylight,tintWater} from './src/daylight.js'
import {makeSurface} from './src/water.js'
import fs from 'node:fs'
const ground=new Float32Array(111000).fill(211)
const light=daylight(root,ground)
assert.equal(light.roofs[i],10)
assert.equal(light.shade[i],255)
assert.equal(light.shade[0],0)
const depth=new Uint16Array(111000),next=depth.slice()
next[i]=500
tintWater(rgba,depth,next,0,null,null,0,0)
assert.equal(rgba[i*4+3],0)
tintWater(rgba,depth,next,.5,null,null,0,0)
const alpha=rgba[i*4+3]
tintWater(rgba,depth,next,1,null,null,0,0)
assert(alpha>0&&rgba[i*4+3]>alpha)
const waves=makeSurface(terrain,light)
waves.frame(depth,next,1,null)
waves.tick(500,.5)
assert.equal(waves.surface.material.uniforms.alpha.value,.5)
if(process.env.SHADER_DIR){
 const m=waves.surface.material
 for(const [ext,src] of [['vert',m.vertexShader],['frag',m.fragmentShader]]){
  fs.writeFileSync(process.env.SHADER_DIR+'/water.'+ext,src.replace('#include <colorspace_fragment>',T.ShaderChunk.colorspace_fragment))
 }
}
console.log('Roof shading, wet/dry threshold and depth interpolation passed')
// Read the project's indexed campus roof geometry without a DOM image decoder.
const glb=fs.readFileSync('web/campus.glb')
const size=glb.readUInt32LE(12),doc=JSON.parse(glb.subarray(20,20+size).toString())
const campus=new T.Group()
function attribute(id,width){
 const a=doc.accessors[id],view=doc.bufferViews[a.bufferView]
 const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
 return new T.BufferAttribute(new C(glb.buffer,glb.byteOffset+28+size+(view.byteOffset||0)+(a.byteOffset||0),width*a.count),width)
}
for(const node of doc.nodes.filter(n=>/^bldg_.*_roof$/.test(n.name))){
 const p=doc.meshes[node.mesh].primitives[0]
 const g=new T.BufferGeometry().setAttribute('position',attribute(p.attributes.POSITION,3)).setIndex(attribute(p.indices,1))
 const o=new T.Mesh(g)
 o.name=node.name
 if(node.matrix)o.applyMatrix4(new T.Matrix4().fromArray(node.matrix))
 campus.add(o)
}
const elev=fs.readFileSync('web/ground.bin')
const lighting=daylight(campus,new Float32Array(elev.buffer,elev.byteOffset,111000))
const shadows=lighting.shade.filter((v,i)=>v&&!lighting.roofs[i]).length
assert(shadows>0&&shadows<111000)
console.log(campus.children.length,'campus roofs,',shadows,'shaded off-roof cells')
