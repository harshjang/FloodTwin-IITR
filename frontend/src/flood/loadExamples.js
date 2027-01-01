import { toScene } from '../geometry.js'

// Private viewer fixture. External model outputs require a separately agreed adapter.
export function loadExamples(data, site) {
  if (data?.source !== 'synthetic' || data.depthUnit !== 'm' || !data.label?.trim()) {
    throw new Error('Expected labelled synthetic depths in metres')
  }
  const { grid, minutes, scenarios } = data
  if (grid?.origin !== 'southwest' || grid.rowOrder !== 'south-to-north') {
    throw new Error('Unsupported grid orientation')
  }
  const { eastM, northM, cellM, columns, rows } = grid
  if (![columns,rows].every(n => Number.isSafeInteger(n) && n > 0) ||
      ![eastM,northM,cellM,site.width,site.depth].every(Number.isFinite) ||
      cellM <= 0 || eastM < 0 || northM < 0 ||
      eastM + columns*cellM > site.width || northM + rows*cellM > site.depth) {
    throw new Error('Invalid grid dimensions or extent')
  }
  if (!Array.isArray(minutes) || !minutes.length ||
      minutes.some((t,i) => !Number.isFinite(t) || t < 0 || (i > 0 && t <= minutes[i-1]))) {
    throw new Error('Expected increasing elapsed minutes')
  }
  if (!Array.isArray(scenarios) || scenarios.length!==2) throw new Error('Expected two synthetic examples')
  // The map and history always report B minus A, regardless of file order.
  const series = ['A','B'].map(side => {
    const id = 'example-' + side.toLowerCase()
    const example = scenarios.find(s => s?.id===id)
    if (example?.name!=='Synthetic example ' + side) {
      throw new Error('Expected a unique, correctly labelled synthetic example ' + side)
    }
    const {name,frames} = example
    if (!Array.isArray(frames) || frames.length !== minutes.length) {
      throw new Error('Frame count mismatch for ' + id)
    }
    return {id,name,frames:frames.map((frame,i) => {
      const context = id + ' at ' + minutes[i] + ' min'
      if (!Array.isArray(frame) || frame.length !== rows ||
          frame.some(row => !Array.isArray(row) || row.length !== columns)) {
        throw new Error('Grid shape mismatch for ' + context)
      }
      const depths = frame.flat()
      if (depths.some(d => d !== null && (!Number.isFinite(d) || d < 0))) {
        throw new Error('Invalid depth for ' + context)
      }
      return {minute:minutes[i],depths}
    })}
  })
  const cells = Array.from({length:rows*columns},(_,i) => {
    const east = eastM + (i%columns + 0.5)*cellM
    const north = northM + (Math.floor(i/columns) + 0.5)*cellM
    const [x,,z] = toScene(site,east,north)
    return {x,z}
  })
  return {source:data.source,label:data.label,depthUnit:data.depthUnit,cellM,cells,scenarios:series}
}
