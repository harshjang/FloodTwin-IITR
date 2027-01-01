import React, { useEffect, useRef, useState } from 'react'
import { Pause, Play, RotateCcw } from 'lucide-react'
import { bands, cellText, changeBands, depthBand, differenceFrame, formatCm, preview, compareDepths } from './depths.js'

const [a,b] = preview.scenarios
const maps = [...preview.scenarios, {
  id:'difference', name:'Depth difference (B − A)',
  frames:a.frames.map((frame,i) => differenceFrame(frame,b.frames[i]))
}]

function Comparison({step,scenario,children}) {
  const [a,b] = preview.scenarios.map(s => s.frames[step].depths)
  const {stats,wetAreaChange} = compareDepths(a,b,preview.cellM)
  const total = preview.cells.length * preview.cellM ** 2
  return <table className="comparison">
    <caption><span className="sr-only">Depth comparison · {preview.scenarios[0].frames[step].minute} min</span>{children}</caption>
    <thead><tr><th scope="col">Example</th><th scope="col">Wet area</th><th scope="col">Max depth</th></tr></thead>
    <tbody>{stats.map(({wetArea,maxCm,coverage},i) =>
      <tr key={preview.scenarios[i].id} className={scenario===i ? 'active' : ''}>
        <th scope="row">{preview.scenarios[i].name.replace('Synthetic example ','')}{scenario===i && ' · Map'}</th>
        <td style={{'--share':100*wetArea/total+'%'}}>{coverage ? wetArea+' m²' : '—'}</td>
        <td>{coverage ? formatCm(maxCm)+' cm' : '—'}</td>
      </tr>
    )}</tbody>
    <tfoot><tr><td colSpan="3">{wetAreaChange === null ? 'No shared readings' :
      <>Wet area (B − A) <b>{wetAreaChange > 0 && '+'}{wetAreaChange} m²</b>
        {' '}<span>Shared {stats[0].coverage}/{total} m²</span></>}</td></tr></tfoot>
  </table>
}

const cellOptions = preview.cells.map((_,i) => {
  const row = Math.floor(i/preview.columns)
  const col = i%preview.columns
  return {index:(preview.rows-1-row)*preview.columns+col, label:String.fromCharCode(65+col)+(row+1)}
})

function CellInspector({cell,setCell,frame,compact}) {
  const value = frame.depths[cell]
  return <div className="cell-inspector">
    <select aria-label="Inspect flood cell" value={cell ?? ''}
      onChange={e => setCell(e.target.value==='' ? null : Number(e.target.value))}>
      <option value="">Inspect cell</option>
      {cellOptions.map(({index,label}) => <option key={index} value={index}>Cell {label}</option>)}
    </select>
    {cell===null ? <span>{compact ? '5 m grid' : 'Tap a 5 m grid cell'}</span> : <>
      <output>{value===null ? 'No data' :
        (frame.difference ? 'B − A' : 'Depth')+' '+cellText(value,frame.difference)+' cm'}</output>
      <button aria-label="Clear flood cell" onClick={() => setCell(null)}>×</button>
    </>}
  </div>
}

function CellHistory({cell,step,pause}) {
  const dialog = useRef(null)
  const {label} = cellOptions.find(option => option.index===cell)
  return <>
    <button aria-haspopup="dialog" onClick={() => {
      pause()
      dialog.current.showModal()
    }}>History</button>
    <dialog ref={dialog} className="cell-history" aria-labelledby="history-title"
      onKeyDown={e => { if (e.key==='Escape') e.stopPropagation() }}>
      <h2 id="history-title">Cell {label} · Depth history</h2>
      <table>
        <caption>Synthetic depths in centimetres</caption>
        <thead><tr><th scope="col">Time</th><th scope="col">A</th><th scope="col">B</th><th scope="col">B − A</th></tr></thead>
        <tbody>{a.frames.map(({minute},i) =>
          <tr key={minute} aria-current={i===step ? 'time' : undefined}>
            <th scope="row">{minute} min</th>
            {maps.map(({id,frames}) => {
              const {depths,difference} = frames[i]
              return <td key={id}>{depths[cell]===null ? 'No data' : cellText(depths[cell],difference)}</td>
            })}
          </tr>
        )}</tbody>
      </table>
      <form method="dialog"><button>Close</button></form>
    </dialog>
  </>
}

export default function Playback({scene, inspecting,cell,setCell}) {
  const [scenario,setScenario] = useState(0)
  const [step,setStep] = useState(preview.scenarios[0].frames.length-1)
  const [playing,setPlaying] = useState(false)
  const [numbers,setNumbers] = useState(false)
  const [compare,setCompare] = useState(false)
  const {frames,name} = maps[scenario]
  const frame = frames[step]
  const legend = frame.difference ? changeBands : bands
  const end = step===frames.length-1

  useEffect(() => {
    scene.showFrame(frame,numbers,cell)
  },[scene,frame,numbers,cell])

  useEffect(() => {
    if (!playing) return
    if (inspecting || end) {
      setPlaying(false)
      return
    }
    const timer = setTimeout(() => setStep(step+1),1500)
    return () => clearTimeout(timer)
  },[playing,inspecting,end,step])

  if (inspecting) return null
  const Icon = playing ? Pause : end ? RotateCcw : Play
  const inspector = <CellInspector cell={cell} setCell={setCell} frame={frame} compact={compare}/>
  return <section className="depth-key" aria-label="Synthetic depth playback">
    <div className="scenario">
      <select aria-label="Flood scenario" value={scenario} onChange={e => {
        setPlaying(false)
        setScenario(Number(e.target.value))
      }}>
        {maps.map(({id,name},i) => <option key={id} value={i}>{name}</option>)}
      </select>
      <output>{frame.minute} min</output>
    </div>
    <div className="timeline">
      <button onClick={() => {
        if (end) setStep(0)
        setPlaying(!playing)
      }}><Icon size={15}/>{playing ? 'Pause' : end ? 'Replay' : 'Play'}</button>
      <input type="range" min="0" max={frames.length-1} value={step}
        aria-label="Elapsed time" aria-valuetext={frame.minute+' minutes'}
        onChange={e => {
          setPlaying(false)
          setStep(e.target.valueAsNumber)
        }}/>
    </div>
    <div className="depth-tools">
      <button aria-pressed={numbers} onClick={() => setNumbers(!numbers)}>Cell values</button>
      <button aria-expanded={compare} onClick={() => setCompare(!compare)}>Compare A &amp; B</button>
      {cell!==null && <CellHistory cell={cell} step={step} pause={() => setPlaying(false)}/>}
    </div>
    {numbers && <table className="sr-only">
      <caption>{name} at {frame.minute} minutes. Depth in centimetres, north to south, west to east.</caption>
      <tbody>{Array.from({length:preview.rows},(_,row) => {
        const start = (preview.rows-1-row)*preview.columns
        return <tr key={row}>{frame.depths.slice(start,start+preview.columns).map((d,col) =>
          <td key={col}>{d===null ? 'No data' : cellText(d,frame.difference)}</td>
        )}</tr>
      })}</tbody>
    </table>}
    {compare && <Comparison step={step} scenario={scenario}>{inspector}</Comparison>}
    <div className="bands"><b>cm</b>{[...legend,depthBand(null)].map(band =>
      <span key={band.label}><i style={{background:band.color}}/>{band.label}</span>
    )}</div>
    {!compare && inspector}
    <small>{preview.label}</small>
  </section>
}
