import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { blocks, roads, paths, crossings, makeTrees, layers, width, depth, elevation } from './fixture.js'
import { addBuilding, hipRoof } from './buildings.js'
import { depthOverlay, paintGrid } from './flood/overlay.js'
import { preview } from './flood/depths.js'
import { surface, batchSurfaces } from './terrain.js'

function populate(scene) {
  const groups = Object.fromEntries(layers.map(name => [name, new T.Group()]))
  scene.add(...Object.values(groups))
  const cube = new T.BoxGeometry()
  const crown = new T.IcosahedronGeometry(1, 1)
  const batches = new Map()
  let buildingId

  function shape(layer, color, x,y,z, w,h,d, geometry = cube) {
    const key = layer + color
    if (!batches.has(key)) batches.set(key, { layer, color, geometry, matrices: [], ids: [] })
    if (layer === 'Buildings') batches.get(key).ids.push(buildingId)
    const [cx,cz] = layer==='Buildings' ? blocks[buildingId] : [x,z]
    batches.get(key).matrices.push(new T.Matrix4().makeScale(w,h,d).setPosition(x,y+elevation(cx,cz),z))
  }

  surface(groups.Terrain,0,0,width,depth,-5,0)
  for (const [x,z,w,d] of roads) {
    const kerbWidth = Math.min(w+3,width-2*Math.abs(x))
    const kerbDepth = Math.min(d+3,depth-2*Math.abs(z))
    surface(groups.Roads,x,z,kerbWidth,kerbDepth,0,0.16,'#ece7d7')
    surface(groups.Roads,x,z,w,d,0.08,0.28,'#667378')
  }
  const [cx,cz,length] = roads[0]
  for (let x=cx-length/2+5; x+2<=cx+length/2; x+=8) {
    const junction = roads.some(([rx,rz,w,d]) =>
      d>w && Math.abs(x-rx)<=w/2+2 && Math.abs(cz-rz)<=d/2)
    if (!junction && crossings.every(cx => Math.abs(x-cx)>4)) {
      surface(groups.Roads,x,cz,4,0.4,0.27,0.35,'#fff3cf')
    }
  }
  for (const [x,z,w,d] of paths) {
    surface(groups.Paths,x,z,w,d,0,0.19,'#f2d6ab')
  }
  for (const x of crossings) {
    for (let z=-5; z<=5; z+=1.25) {
      surface(groups.Roads,x,z,3.6,0.65,0.27,0.35,'#fffdf1')
    }
  }
  batchSurfaces(groups.Roads)
  batchSurfaces(groups.Paths)
  const roof = hipRoof()
  blocks.forEach((block,index) => {
    buildingId = index
    addBuilding(shape,roof,block)
  })
  makeTrees().forEach(([x,z],i) => {
    const size = 2.1 + (i*7%11)/10
    shape('Trees','#695540',x,2,z,0.8,4,0.8)
    const foliage = ['#307458','#7caa48','#286553','#5a953f'][i%4]
    shape('Trees',foliage,x,5,z,size,size*(i%3===0 ? 1.7 : 1.1),size,crown)
    if (i%3!==0) shape('Trees',foliage,x+0.9,6.5,z-0.5,size*0.8,size*0.85,size*0.8,crown)
  })
  for (const {layer,geometry,color,matrices,ids} of batches.values()) {
    const mesh = new T.InstancedMesh(geometry,new T.MeshStandardMaterial({color,flatShading:true}),matrices.length)
    mesh.userData.ids = ids
    matrices.forEach((matrix,i) => mesh.setMatrixAt(i,matrix))
    mesh.castShadow = mesh.receiveShadow = true
    groups[layer].add(mesh)
  }
  return groups
}

export function createScene(canvas,onSelect,onCell) {
  const renderer = new T.WebGLRenderer({canvas,antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.autoUpdate = false
  renderer.shadowMap.needsUpdate = true
  renderer.shadowMap.type = T.PCFShadowMap
  const scene = new T.Scene()
  const groups = populate(scene)
  const flood = depthOverlay(preview)
  scene.add(flood)
  const sun = new T.DirectionalLight(0xffedd3,2.45)
  sun.position.set(-135,155,95)
  sun.castShadow = true
  Object.assign(sun.shadow.camera,{left:-190,right:190,top:190,bottom:-190})
  sun.shadow.mapSize.set(2048,2048)
  sun.shadow.normalBias = 0.08
  sun.shadow.radius = 2
  scene.add(sun,new T.HemisphereLight(0xe3f4ff,0xffebcf,1.7))

  const camera = new T.OrthographicCamera(-1,1,1,-1,1,1500)
  camera.position.set(195,260,350)
  const controls = new OrbitControls(camera,canvas)
  controls.maxPolarAngle = Math.PI*0.47
  controls.minZoom = 0.6
  controls.maxZoom = 9
  let pendingDraw
  function render() {
    pendingDraw = undefined
    // Keep both flood presets readable, but respect occlusion at street-level angles.
    flood.material.depthTest = controls.getPolarAngle() > T.MathUtils.degToRad(35)
    renderer.render(scene,camera)
  }
  function draw() {
    pendingDraw ??= requestAnimationFrame(render)
  }
  controls.addEventListener('change',draw)
  controls.listenToKeyEvents(canvas)
  const ray = new T.Raycaster()
  const normal = new T.Color(1,1,1)
  const highlight = new T.Color(0.08,1.7,2.6)
  let selected = null
  function select(id) {
    if (id===selected) return
    selected = id
    for (const mesh of groups.Buildings.children) {
      mesh.userData.ids.forEach((owner,i) => mesh.setColorAt(i,owner===id ? highlight : normal))
      mesh.instanceColor.needsUpdate = true
    }
    onSelect(id)
    draw()
  }
  const listeners = new AbortController()
  const options = {signal:listeners.signal}
  canvas.addEventListener('webglcontextrestored',() => {
    renderer.shadowMap.needsUpdate = true
    draw()
  },options)
  let tap
  canvas.addEventListener('pointerdown',e => {
    tap = e.isPrimary && e.button===0 ? e : null
  },options)
  canvas.addEventListener('pointerup',e => {
    if (tap?.pointerId!==e.pointerId) return
    if (Math.hypot(e.clientX-tap.clientX,e.clientY-tap.clientY)>5) return
    const rect = canvas.getBoundingClientRect()
    ray.setFromCamera(new T.Vector2(
      2*(e.clientX-rect.left)/rect.width-1,
      1-2*(e.clientY-rect.top)/rect.height
    ),camera)
    const hit = groups.Buildings.visible && ray.intersectObjects(groups.Buildings.children)[0]
    if (flood.visible) {
      const cell = ray.intersectObject(flood)[0]
      if (cell && (!hit || !flood.material.depthTest || cell.distance<hit.distance)) {
        const col = Math.min(preview.columns-1,Math.floor(cell.uv.x*preview.columns))
        const row = Math.min(preview.rows-1,Math.floor(cell.uv.y*preview.rows))
        select(null)
        onCell(row*preview.columns+col)
        return
      }
      onCell(null)
    }
    select(hit ? hit.object.userData.ids[hit.instanceId] : null)
  },options)

  let frame
  const stop = () => cancelAnimationFrame(frame)
  controls.addEventListener('start',stop)
  canvas.addEventListener('keydown',stop,options)
  function preset(top) {
    stop()
    const start = performance.now()
    const from = camera.position.clone()
    const target = controls.target.clone()
    const zoom = camera.zoom
    const focus = flood.visible && selected===null
    const centre = focus ? flood.position : new T.Vector3()
    const endZoom = focus ? (top ? 8 : 6) : 1
    const end = top ? new T.Vector3(0,480,0.01).add(centre)
      : focus ? new T.Vector3(100,400,190).add(centre) : controls.position0
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    function animate(now) {
      const t = reduced ? 1 : T.MathUtils.smoothstep(now-start,0,420)
      controls.target.lerpVectors(target,centre,t)
      camera.position.lerpVectors(from,end,t)
      camera.zoom = T.MathUtils.lerp(zoom,endZoom,t)
      camera.updateProjectionMatrix()
      controls.update()
      draw()
      if (t<1) frame = requestAnimationFrame(animate)
    }
    animate(start)
  }
  const observer = new ResizeObserver(() => {
    const {clientWidth:w,clientHeight:h} = canvas
    if (!w || !h) return
    const scale = Math.max(395/w,245/h)/2
    Object.assign(camera,{left:-w*scale,right:w*scale,top:h*scale,bottom:-h*scale})
    camera.updateProjectionMatrix()
    renderer.setSize(w,h,false)
    draw()
  })
  observer.observe(canvas)
  return {
    select, preset,
    showFrame(frame,numbers,cell) {
      paintGrid(flood.material.map,preview,frame,numbers,cell)
      draw()
    },
    showDepths(visible) {
      flood.visible = visible
      select(null)
      preset(visible)
    },
    applyLayers(settings) {
      const hidingBuildings = groups.Buildings.visible && !settings.Buildings.visible
      for (const name of layers) {
        const {visible,opacity} = settings[name]
        const group = groups[name]
        const casts = name==='Buildings' || name==='Trees'
        if (casts && group.visible!==visible) renderer.shadowMap.needsUpdate = true
        group.visible = visible
        for (const mesh of group.children) {
          const material = mesh.material
          if (material.opacity===opacity/100) continue
          material.opacity = opacity/100
          if (material.transparent!==(opacity<100)) {
            material.transparent = opacity<100
            material.depthWrite = !material.transparent
            material.needsUpdate = true
            if (casts) {
              mesh.castShadow = opacity===100
              renderer.shadowMap.needsUpdate = true
            }
          }
        }
      }
      if (hidingBuildings) select(null)
      draw()
    },
    reset() {
      if (flood.visible && selected===null) return preset(true)
      stop()
      controls.reset()
      draw()
    },
    zoom(factor) {
      stop()
      camera.zoom = T.MathUtils.clamp(camera.zoom*factor,controls.minZoom,controls.maxZoom)
      camera.updateProjectionMatrix()
      draw()
    },
    orbit(angle) {
      stop()
      camera.position.sub(controls.target).applyAxisAngle(camera.up,angle).add(controls.target)
      controls.update()
    },
    dispose() {
      stop()
      cancelAnimationFrame(pendingDraw)
      listeners.abort()
      observer.disconnect()
      controls.dispose()
      scene.traverse(object => {
        if (!object.isMesh) return
        object.geometry.dispose()
        object.material.map?.dispose()
        object.material.dispose()
        object.dispose?.()
      })
      sun.shadow.dispose()
      renderer.dispose()
    }
  }
}
