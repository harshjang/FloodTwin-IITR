import React, { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Waves, Layers, Mountain, Building2, Route, Trees, Plus, Minus, RotateCw,
  RotateCcw, Scan, FlaskConical, Mouse, ChevronDown, Footprints } from 'lucide-react'
import { blocks, layers, width, depth, elevation, elevationColors } from './fixture.js'
import { toPlan } from './geometry.js'
import Playback from './flood/Playback.jsx'
import './style.css'

const icons = [Mountain, Building2, Route, Footprints, Trees]
const compact = window.matchMedia('(max-width:760px), (max-height:500px), (max-width:935px) and (max-height:620px)')
const defaults = Object.fromEntries(layers.map(name => [name,{visible:true,opacity:100}]))
const actions = [
  ['Zoom in', Plus, scene => scene.zoom(1.25)],
  ['Zoom out', Minus, scene => scene.zoom(0.8)],
  ['Orbit left', RotateCcw, scene => scene.orbit(-Math.PI/8)],
  ['Orbit right', RotateCw, scene => scene.orbit(Math.PI/8)],
  ['Reset view', Scan, scene => scene.reset()]
]

function App() {
  const canvas = useRef(null)
  const scene = useRef(null)
  const [status,setStatus] = useState('loading')
  const [attempt,setAttempt] = useState(0)
  const [selected,setSelected] = useState(null)
  const [cell,setCell] = useState(null)
  const [showDepths,setShowDepths] = useState(false)
  function toggleDepths() {
    setCell(null)
    scene.current.showDepths(!showDepths)
    setShowDepths(!showDepths)
  }
  const [settings,setSettings] = useState(defaults)
  const count = layers.filter(name => settings[name].visible).length
  function applyLayers(next) {
    scene.current.applyLayers(next)
    setSettings(next)
  }
  const ready = status === 'ready'
  const centre = selected===null ? null : toPlan({width,depth},blocks[selected][0],0,blocks[selected][1])
  const [open,setOpen] = useState(!compact.matches)
  const layerButton = useRef(null)
  useEffect(() => {
    function resize() {
      if (!compact.matches) return
      if (layerButton.current.parentElement.contains(document.activeElement)) layerButton.current.focus()
      setOpen(false)
    }
    compact.addEventListener('change',resize)
    return () => compact.removeEventListener('change',resize)
  },[])
  function closeLayers() {
    setOpen(false)
    layerButton.current.focus()
  }
  function clearSelection() {
    scene.current?.select(null)
    canvas.current.focus()
  }
  useEffect(() => {
    let active = true
    const element = canvas.current
    const lost = event => {
      event.preventDefault()
      setStatus('lost')
    }
    const restored = () => setStatus('ready')
    element.addEventListener('webglcontextlost',lost)
    import('./scene.js').then(({createScene}) => {
      if (!active) return
      scene.current = createScene(element,id => {
        if (id!==null) setCell(null)
        setSelected(id)
      },setCell)
      element.addEventListener('webglcontextrestored',restored)
      setStatus('ready')
      if (attempt>0) element.focus()
    }).catch(error => {
      console.error(error)
      if (active) setStatus('error')
    })
    return () => {
      active = false
      element.removeEventListener('webglcontextlost',lost)
      element.removeEventListener('webglcontextrestored',restored)
      scene.current?.dispose()
      scene.current = null
    }
  }, [attempt])

  return <>
    <header>
      <strong><Waves size={30}/> FloodTwin <small>IITR</small></strong>
      <span className="badge"><FlaskConical size={15}/> Synthetic example</span>
    </header>
    <main onKeyDown={e => {
      if (e.key!=='Escape') return
      if (selected!==null) clearSelection()
      else if (cell!==null) setCell(null)
      else if (open) closeLayers()
    }}>
      <aside aria-label="Scene layers" className={open ? 'expanded' : ''}>
        <button ref={layerButton} className="heading" aria-expanded={open} onClick={() => setOpen(!open)}>
          <Layers size={19}/> Scene layers <ChevronDown size={17}/>
        </button>
        {open && <section>
          <div className="layer-summary">
            <span>{count} of {layers.length} visible</span>
            <button disabled={!ready} onClick={() => applyLayers(defaults)}>Reset layers</button>
          </div>
          {layers.map((name,i) => {
            const Icon = icons[i]
            const {visible,opacity} = settings[name]
            const update = change => applyLayers({...settings,[name]:{visible,opacity,...change}})
            return <div key={name}>
              <label>
                <Icon size={18}/>{name}
                <input type="checkbox" checked={visible} disabled={!ready}
                  onChange={e => update({visible:e.target.checked})}/>
              </label>
              <div className="opacity">
                <input type="range" min="10" max="100" step="5" value={opacity}
                  aria-label={name+' opacity'} aria-valuetext={opacity+'%'}
                  disabled={!ready || !visible} onChange={e => update({opacity:e.target.valueAsNumber})}/>
                <span>{visible ? opacity+'%' : 'Off'}</span>
              </div>
            </div>
          })}
          {settings.Terrain.visible && <div className="elevation">
            Synthetic elevation
            <div style={{background:'linear-gradient(to right,'+elevationColors.join(',')+')'}}/>
            <div><span>Low · 0 m</span><span>6 m</span><span>12 m · High</span></div>
          </div>}
          <select aria-label="Inspect building" disabled={!ready || !settings.Buildings.visible}
            value={selected ?? ''} onChange={e => {
              scene.current.select(e.target.value==='' ? null : Number(e.target.value))
              if (compact.matches) closeLayers()
            }}>
            <option value="">Inspect a building</option>
            {blocks.map((_,i) => <option key={i} value={i}>Building {i+1}</option>)}
          </select>
          <p>Synthetic site in metres. No survey or flood results.</p>
        </section>}
      </aside>
      <article className={showDepths ? 'flood-view' : ''}>
        <canvas key={attempt} tabIndex={0} ref={canvas} aria-label="Synthetic 3D scene. Arrow keys pan. Escape clears selection or closes layers."/>
        {ready && !showDepths && count===0 && <button className="empty" onClick={() => applyLayers(defaults)}>Show all layers</button>}
        {ready && <div className="views">
          <button onClick={() => scene.current.preset(false)}>3D view</button>
          <button onClick={() => scene.current.preset(true)}>Top view</button>
          <button aria-pressed={showDepths} onClick={toggleDepths}>Flood depth</button>
        </div>}
        {showDepths && <Playback scene={scene.current} inspecting={!ready || selected!==null} cell={cell} setCell={setCell}/>}
        {ready && selected!==null && <div className="details" aria-live="polite">
          <b>Building {selected+1} · Synthetic</b>
          <span>Footprint {blocks[selected][2]} × {blocks[selected][3]} m · Walls {blocks[selected][4]} m</span>
          <span>Centre from SW · {centre[0]} m east · {centre[1]} m north</span>
          <span>Ground elevation · {elevation(blocks[selected][0],blocks[selected][1])} m</span>
          {showDepths && <span>Synthetic grid · Depth in cm · — = no data</span>}
          <button aria-label="Clear selection" onClick={clearSelection}>×</button>
        </div>}
        {status !== 'ready' && <div role="status">{status === 'loading' ? 'Loading scene…' :
          status === 'lost' ? '3D view unavailable. Waiting for graphics to recover. Reload if this persists.' :
          <>3D view unavailable. Check that WebGL 2 is enabled.
            <button onClick={() => {
              setStatus('loading')
              setAttempt(n => n+1)
            }}>Retry 3D view</button>
          </>}</div>}
        <nav aria-label="Camera">
          {actions.map(([name,Icon,run]) =>
            <button key={name} title={name} aria-label={name} disabled={status !== 'ready'}
              onClick={() => run(scene.current)}><Icon size={20}/></button>)}
        </nav>
      </article>
    </main>
    <footer><Mouse size={16}/> Drag to orbit · Right-drag or use arrow keys to pan · Scroll to zoom</footer>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
