import {writeArrayBuffer} from 'geotiff'
import proj4 from 'proj4'
import rings from './rings.json' with {type:'json'}
const W=500,N=111000
export async function grid(){
 const r=await fetch('domain.dat')
 if(!r.ok)throw Error('Missing domain')
 const raw=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 return Array.from({length:13},(_,i)=>new Float64Array(raw,i*N*8,N))
}
// Reconstruct representative specific discharge at saved times from the shared
// wetted face, water level gradient and Manning roughness. No dry-face crossing.
export function currents(h,[z,a,n,,east,south,,,road,,pave],plan,zones){
 const field=new Float32Array(N*2)
 const rough=i=>n[i]+((plan.mask&2)&&(plan.points?.length?zones[i]===2:pave[i])?.009*road[i]:0)
 function face(i,j,width,axis){
  if(!width||!a[j])return
  const u=z[i]+h[i]/1e4,v=z[j]+h[j]/1e4,d=Math.max(u,v)-Math.max(z[i],z[j])
  if(d<.001||Math.abs(u-v)<.0001)return
  const q=Math.sign(u-v)*width*d**(5/3)*Math.sqrt(Math.abs(u-v))*2/(rough(i)+rough(j))
  field[2*i+axis]+=q;field[2*j+axis]+=q
 }
 for(let i=0;i<N;i++)if(a[i]){
  face(i,i+1,east[i],0);face(i,i+W,south[i],1)
 }
 for(let i=0;i<N;i++){
  const k=h[i]>=10?5000/h[i]:0
  field[2*i]*=k;field[2*i+1]*=k
 }
 return field
}
export function clusters(peak,a,road,roads=false){
 const seen=new Uint8Array(N),out=[]
 for(let start=0;start<N;start++){
  if(seen[start]||peak[start]<500||!a[start]||(roads&&road[start]<.5))continue
  const queue=[start];seen[start]=1
  let i=start,area=0,paved=0
  for(let k=0;k<queue.length;k++){
   const j=queue[k]
   if(peak[j]>peak[i])i=j
   area+=a[j];paved+=road[j]
   for(const l of [j-500,j+500,j-1,j+1]){
    if(!a[l]||seen[l]||peak[l]<500||Math.abs(l%500-j%500)>1||(roads&&road[l]<.5))continue
    seen[l]=1;queue.push(l)
   }
  }
  out.push({i,area,road:paved,cm:peak[i]/100})
 }
 return out.sort((x,y)=>roads?y.road-x.road:y.area-x.area)
}
export function buildings(peak){
 return Object.entries(rings).map(([id,cells])=>{
  const i=cells.reduce((a,b)=>peak[b]>peak[a]?b:a,cells[0])
  return {id,i,cm:peak[i]/100}
 }).filter(x=>x.cm>=5).sort((a,b)=>b.cm-a.cm)
}
export function geo(items,summary){
 const features=items.map(({i,...props})=>({type:'Feature',properties:{...props,scenario:summary.name,rate:summary.rate,threshold_cm:5},geometry:{type:'Point',coordinates:proj4('+proj=utm +zone=43 +datum=WGS84 +units=m','EPSG:4326',[779681.5+i%500,3307271.5-Math.floor(i/500)])}}))
 return JSON.stringify({type:'FeatureCollection',features})
}
export function raster(peak,a,difference=false,table=false,description=''){
 return writeArrayBuffer(Float32Array.from(peak,(v,i)=>a[i]?v/10000:-9999),{
  width:500,height:222,ModelPixelScale:[1,1,0],ModelTiepoint:[0,0,0,779681,3307272,0],
  GTModelTypeGeoKey:1,GTRasterTypeGeoKey:1,ProjectedCSTypeGeoKey:32643,ProjLinearUnitsGeoKey:9001,
  GDAL_NODATA:'-9999',ImageDescription:description?description:table?'FloodTwin | hypothetical depth below ground (m), 0.02 m resolution, clipped at zero':difference?'FloodTwin | selected maximum minus baseline maximum (m)':'FloodTwin | maximum sampled water depth (m)'})
}
export function series(text){
 const rows=text.trim().split(/\r?\n/).map(s=>s.trim().split(','))
 if(/^minute/i.test(rows[0][0]))rows.shift()
 if(!rows.length||rows.length>360||rows.some(([m,r,...rest],i)=>rest.length||!r?.trim()||!Number.isInteger(+m)||+m>(360)||!(+m>+(rows[i-1]?.[0]||0))||!(+r>=0&&+r<=150)))throw Error('Use increasing end minutes (1–360) and 0–150 mm/h')
 return rows.map(([m,r])=>[+m*60,+r])
}

export function pipeGeo(network,m,summary){
 const coords=i=>proj4('+proj=utm +zone=43 +datum=WGS84 +units=m','EPSG:4326',[779681.5+i%500,3307271.5-Math.floor(i/500)])
 const dest=coords(network.hub)
 const features=network.links.map(({i,length,capacity})=>({
  type:'Feature',properties:{hypothetical:true,cell:i,time_s:m.time_s||0,model_length_m:length,
   diameter_mm:summary.diameter,capacity_m3:capacity,fill_pct:m['fill_'+i+'_pct']||0},
  geometry:i===network.hub?{type:'Point',coordinates:dest}:{type:'LineString',coordinates:[coords(i),dest]}
 }))
 features.push({type:'Feature',geometry:{type:'Point',coordinates:dest},
  properties:{hypothetical:true,role:'junction',time_s:m.time_s||0,stored_m3:m.junction_m3||0,overflow_m3:m.surcharge_m3||0,discharged_m3:m.outfall_m3||0}})
 return JSON.stringify({type:'FeatureCollection',features})
}
