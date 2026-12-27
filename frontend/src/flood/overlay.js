import * as T from 'three'
import { elevation } from '../fixture.js'
import { depthBand } from './depths.js'

// Paint the synthetic cells once, with north at the top of the texture.
function paintGrid({columns,rows,frame}) {
  const canvas = document.createElement('canvas')
  const size = 96
  canvas.width = columns*size
  canvas.height = rows*size
  const ctx = canvas.getContext('2d')
  ctx.font = 'bold 38px sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  frame.depths.forEach((value,i) => {
    const x = i%columns*size
    const y = (rows-1-Math.floor(i/columns))*size
    ctx.fillStyle = depthBand(value).color
    ctx.fillRect(x,y,size,size)
    ctx.strokeStyle = '#ffffffaa'
    ctx.lineWidth = 2
    ctx.strokeRect(x,y,size,size)
    ctx.fillStyle = value===null || value>0.1 ? '#ffffff' : '#103552'
    ctx.fillText(value===null ? '—' : String(Math.round(value*100)),x+size/2,y+size/2)
  })
  const texture = new T.CanvasTexture(canvas)
  texture.colorSpace = T.SRGBColorSpace
  return texture
}

export function depthOverlay(data) {
  const {columns,rows,cellM,cells} = data
  const first = cells[0]
  const last = cells.at(-1)
  const x = (first.x+last.x)/2
  const z = (first.z+last.z)/2
  const w = columns*cellM
  const d = rows*cellM
  const geometry = new T.PlaneGeometry(w,d,Math.ceil(w),Math.ceil(d))
  geometry.rotateX(-Math.PI/2)
  const points = geometry.attributes.position
  for (let i=0; i<points.count; i++) {
    // Cartographic offset above the 0.35 m road paint, independent of depth.
    points.setY(i,elevation(x+points.getX(i),z+points.getZ(i))+0.4)
  }
  const mesh = new T.Mesh(geometry,new T.MeshBasicMaterial({map:paintGrid(data)}))
  mesh.position.set(x,0,z)
  mesh.visible = false
  return mesh
}
