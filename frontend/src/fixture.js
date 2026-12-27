import site from './site.json' with { type: 'json' }
import { loadGeometry } from './geometry.js'

export const layers = ['Terrain', 'Buildings', 'Roads', 'Paths', 'Trees']

export const { width, depth, blocks, roads } = loadGeometry(site)

// Invented terraces. Keep building rows level and put slopes in the gaps.
function ramp(value, start, end) {
  const t = Math.max(0,Math.min(1,(value-start)/(end-start)))
  return t*t*(3-2*t)
}

export function elevation(x,z) {
  return 3*(1-ramp(x,-60,-40)) + 2*(1-ramp(x,33,55))
    + 4*(1-ramp(z,-15,15)) + 2*(1-ramp(z,-94,-66))
    + (1-ramp(z,70,95))
}

export const elevationColors = ['#579d89','#adca84','#ecd48b']

// Routes start at each south-facing entrance. Two turn around another building.
export const entranceRoutes = blocks.map(([x,z,,d]) => {
  const door = [x,z+d/2]
  if (x===88 && z===-55) return [door,[x,-41],[65,-41],[65,-7]]
  if (x===-95 && z===28) return [door,[x,42],[-126,42]]
  return [door,[x,z<0 ? -7 : 73]]
})

export const crossings = [-91,-7,87]
const walks = [
  ...entranceRoutes,
  [[-91,7],[-91,14],[-120,14],[-120,42]],
  [[-7,7],[-7,13],[0,13],[0,73]],
  [[87,7],[87,18],[57,18],[57,59],[89,59]],
  [[-19,70],[17,70]]
]

// Extend each end by half the path width to join corners without gaps.
export const paths = walks.flatMap(points => points.slice(1).map(([x,z],i) => {
  const [a,b] = points[i]
  return [(x+a)/2,(z+b)/2,Math.abs(x-a)+2.4,Math.abs(z-b)+2.4]
}))

export function makeTrees() {
  const trees = [[-85,-29],[-85,-19],[-13,-29],[0,-29],[110,-35],[109,-26],
    [-6,25],[5,25],[-6,40],[5,40],[-6,55],[5,55],[69,55],[78,55],[70,66],[79,66]]
  for (let x = -138; x <= 138; x += 9) {
    for (const z of [-88,-11,11,88]) {
      if (Math.abs(z) === 11 && Math.abs(Math.abs(x)-130) < 7) continue
      if (Math.abs(Math.abs(x)-49) > 8) trees.push([x,z])
    }
  }
  for (const x of [-121,-58,58,121]) {
    for (let z = -65; z <= 65; z += 10) {
      if (Math.abs(z)>15) trees.push([x,z])
    }
  }
  const obstacles = [...paths,...blocks,...roads]
  return trees.filter(([x,z]) => !obstacles.some(([px,pz,w,d]) =>
    Math.abs(x-px)<w/2+1.4 && Math.abs(z-pz)<d/2+1.4))
}
