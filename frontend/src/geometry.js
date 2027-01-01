// Synthetic plan coordinates start at the southwest corner, in metres.
export function toScene(site, east, north, up = 0) {
  return [east - site.width/2, up, site.depth/2 - north]
}

export function toPlan(site, x, y, z) {
  return [x + site.width/2, site.depth/2 - z, y]
}

export function loadGeometry(site) {
  if (site?.source !== 'synthetic' || site.units !== 'm') {
    throw new Error('Expected synthetic geometry in metres')
  }
  const { width, depth } = site
  if (![width,depth].every(n => Number.isFinite(n) && n > 0)) {
    throw new Error('Invalid site dimensions')
  }
  function footprints(layer, size) {
    const rows = site[layer]
    if (!Array.isArray(rows) || !rows.length) throw new Error('Missing ' + layer)
    return rows.map((row,i) => {
      const label = layer + '[' + i + ']'
      if (!Array.isArray(row) || row.length !== size || !row.every(Number.isFinite)) {
        throw new Error('Invalid coordinates or dimensions in ' + label)
      }
      const [east,north,w,d] = row
      const [x,,z] = toScene(site,east,north)
      if (row.slice(2).some(n => n <= 0) ||
          Math.abs(x)+w/2 > width/2 || Math.abs(z)+d/2 > depth/2) {
        throw new Error('Invalid footprint or height in ' + label)
      }
      return [x,z,...row.slice(2)]
    })
  }
  return { width, depth, blocks: footprints('buildings',5), roads: footprints('roads',4) }
}
