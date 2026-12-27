import { BufferGeometry, Float32BufferAttribute } from 'three'

// A unit hip roof with its ridge running east-west, scaled per building.
export function hipRoof() {
  const a = [-0.5,0,-0.5], b = [0.5,0,-0.5]
  const c = [0.5,0,0.5], d = [-0.5,0,0.5]
  const left = [-0.32,1,0], right = [0.32,1,0]
  const faces = [a,left,right, a,right,b, b,right,c, c,right,left, c,left,d, d,left,a]
  const roof = new BufferGeometry()
  roof.setAttribute('position', new Float32BufferAttribute(faces.flat(),3))
  roof.computeVertexNormals()
  return roof
}

export function addBuilding(shape, roof, [x,z,w,d,h]) {
  const box = (color,dx,y,dz,width,height,depth) =>
    shape('Buildings',color,x+dx,y,z+dz,width,height,depth)
  const cream = '#fff4db'
  const glass = '#285269'
  const pitched = w > 2*d
  const floors = Math.round(h/3.6)
  const storey = h/floors
  box('#d7cbb6',0,0.15,0,w+2,0.3,d+2)
  box(pitched ? '#edc49d' : '#f7ebd5',0,h/2,0,w,h,d)

  // Arrange individual bays along both pairs of walls.
  for (const side of [-1,1]) {
    for (const alongX of [true,false]) {
      const span = alongX ? w : d
      const edge = side*(alongX ? d : w)/2
      const count = Math.floor(span/3.6)
      const bay = span/count
      for (let floor=0; floor<floors; floor++) {
        for (let i=0; i<count; i++) {
          const offset = (i+0.5)*bay-span/2
          if (alongX && side===1 && floor===0 && Math.abs(offset)<3.5) continue
          box(glass,alongX ? offset : edge,(floor+0.55)*storey,alongX ? edge : offset,
            alongX ? bay*0.62 : 0.22,storey*0.52,alongX ? 0.22 : bay*0.62)
        }
      }
    }
  }
  box(glass,0,1.6,d/2,4.8,2.9,0.3)
  box(cream,0,3.15,d/2+1,7,0.35,2.5)
  for (const side of [-1,1]) box(cream,side*2.9,1.5,d/2+1.8,0.45,3,0.45)
  box(cream,0,h,0,w+1.2,0.5,d+1.2)
  if (pitched) {
    shape('Buildings','#b85639',x,h+0.25,z,w+1.2,d*0.21,d+1.2,roof)
  } else {
    box('#b8b9aa',0,h+0.28,0,w-1,0.1,d-1)
    box(cream,0,h+1,0,5,1.5,4)
    for (const side of [-1,1]) {
      const panels = Math.floor(w/4)
      const pitch = w*0.68/panels
      for (let i=0; i<panels; i++) {
        const offset = (i-(panels-1)/2)*pitch
        box('#426377',offset,h+0.53,side*d*0.29,pitch-0.15,0.4,d*0.2)
      }
    }
  }
}
