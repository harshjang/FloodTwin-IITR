import examples from './examples.json' with { type: 'json' }
import { loadExamples } from './loadExamples.js'
import { width, depth } from '../fixture.js'

const data = loadExamples(examples,{width,depth})
export const preview = {
  ...data,
  columns: examples.grid.columns,
  rows: examples.grid.rows,
  frame: data.scenarios[0].frames.at(-1)
}

export const bands = [
  { label:'Dry', color:'#f6f4eb', max:0 },
  { label:'>0–10', color:'#8de5f5', max:0.10 },
  { label:'>10–20', color:'#168cd3', max:0.20 },
  { label:'>20', color:'#163b93', max:Infinity }
]

export const changeBands = [
  {label:'Shallower',color:'#00695c'},
  {label:'Same',color:'#f6f4eb'},
  {label:'Deeper',color:'#a33c0e'}
]

export function differenceFrame(a,b) {
  return {
    minute:a.minute,
    difference:true,
    depths:a.depths.map((d,i) => d===null || b.depths[i]===null ? null : b.depths[i]-d)
  }
}

const centimetres = new Intl.NumberFormat('en',{maximumFractionDigits:1,useGrouping:false})

export function formatCm(cm,difference=false) {
  if (cm===null) return '—'
  if (cm===0) return '0'
  const sign = cm<0 ? '-' : difference ? '+' : ''
  const magnitude = centimetres.format(Math.abs(cm))
  return sign + (magnitude==='0' ? '<0.1' : magnitude)
}

export function cellText(value,difference) {
  return formatCm(value===null ? null : value*100,difference)
}

export function depthBand(value,difference=false) {
  if (value===null) return {label:'No data',color:'#697483'}
  if (difference) return changeBands[Math.sign(value)+1]
  return bands.find(band => value<=band.max)
}

export function compareDepths(a,b,cellM) {
  const shared = (values,other) => summarizeDepths(values.filter((_,i) => other[i] != null),cellM)
  const first = shared(a,b)
  const second = shared(b,a)
  return {
    stats: [first,second],
    wetAreaChange: first.coverage ? second.wetArea-first.wetArea : null
  }
}

export function summarizeDepths(depths,cellM) {
  const known = depths.filter(d => d !== null)
  const area = cellM ** 2
  return {
    coverage: known.length * area,
    wetArea: known.length ? known.filter(d => d>0).length * area : null,
    maxCm: known.length ? Math.max(...known)*100 : null
  }
}
