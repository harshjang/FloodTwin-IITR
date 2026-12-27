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

export function depthBand(value) {
  if (value===null) return {label:'No data',color:'#697483'}
  return bands.find(band => value<=band.max)
}
