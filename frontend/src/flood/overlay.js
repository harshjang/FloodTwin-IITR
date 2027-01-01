import * as T from 'three'
import { elevation } from '../fixture.js'
import { cellText, depthBand } from './depths.js'

// Reuse one texture throughout playback. North is at the top.
export function paintGrid(texture,{columns,rows},frame,numbers=false,cell=null) {
  const canvas = texture.image
  const size = 96
  if (canvas.width!==columns*size) canvas.width = columns*size
  if (canvas.height!==rows*size) canvas.height = rows*size
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0,0,canvas.width,canvas.height)
  ctx.font = 'bold 38px sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  frame.depths.forEach((value,i) => {
    const x = i%columns*size
    const y = (rows-1-Math.floor(i/columns))*size
    ctx.fillStyle = depthBand(value,frame.difference).color
    ctx.globalAlpha = numbers || value===null ? 1 : value===0 ? 0.22 : 0.83
    ctx.fillRect(x,y,size,size)
    ctx.globalAlpha = 1
    if (i===cell) {
      ctx.lineWidth = 12
      ctx.strokeStyle = '#152f40'
      ctx.strokeRect(x+6,y+6,size-12,size-12)
      ctx.lineWidth = 6
      ctx.strokeStyle = '#ffda52'
      ctx.strokeRect(x+6,y+6,size-12,size-12)
    }
    if (!numbers && value!==null) return
    ctx.strokeStyle = '#ffffffaa'
    ctx.lineWidth = 2
    ctx.strokeRect(x,y,size,size)
    const dark = frame.difference ? value!==0 : value>0.1
    ctx.fillStyle = value===null || dark ? '#ffffff' : '#103552'
    ctx.fillText(cellText(value,frame.difference),x+size/2,y+size/2,size-26)
  })
  ctx.strokeStyle = '#ffffffdd'
  ctx.lineWidth = 5
  ctx.strokeRect(0,0,canvas.width,canvas.height)
  texture.needsUpdate = true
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
  const map = new T.CanvasTexture(document.createElement('canvas'))
  map.colorSpace = T.SRGBColorSpace
  paintGrid(map,data,data.frame)
  // Draw after translucent scene layers so faded trees cannot tint the labels.
  const mesh = new T.Mesh(geometry,new T.MeshBasicMaterial({map,transparent:true,depthWrite:false}))
  mesh.renderOrder = 1
  mesh.position.set(x,0,z)
  mesh.visible = false
  return mesh
}
