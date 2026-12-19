import {Vector3} from 'three'
// Rasterise actual roof triangles in campus metres. No terrain changes to the solver.
export function daylight(root,ground){
 root.updateMatrixWorld(true)
 const roofs=new Float32Array(111000),shade=new Uint8Array(111000)
 const a=new Vector3(),b=new Vector3(),c=new Vector3()
 root.traverse(o=>{
  if(!o.isMesh||!/^bldg_.*_roof(?:_\d+)?$/.test(o.name)&&!/^bldg_.*_roof$/.test(o.parent?.name))return
  const g=o.geometry,p=g.attributes.position
  const vertex=(v,k)=>v.fromBufferAttribute(p,g.index?g.index.getX(k):k).applyMatrix4(o.matrixWorld)
  for(let k=0;k<(g.index?.count??p.count);k+=3){
   vertex(a,k);vertex(b,k+1);vertex(c,k+2)
   const d=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z)
   if(Math.abs(d)<1e-8)continue
   const x0=Math.max(0,Math.floor(Math.min(a.x,b.x,c.x))),x1=Math.min(499,Math.floor(Math.max(a.x,b.x,c.x)))
   const z0=Math.max(0,Math.floor(Math.min(a.z,b.z,c.z))),z1=Math.min(221,Math.floor(Math.max(a.z,b.z,c.z)))
   for(let z=z0;z<=z1;z++)for(let x=x0;x<=x1;x++){
    const u=((b.z-c.z)*(x+.5-c.x)+(c.x-b.x)*(z+.5-c.z))/d
    const v=((c.z-a.z)*(x+.5-c.x)+(a.x-c.x)*(z+.5-c.z))/d
    if(u<0||v<0||u+v>1)continue
    const i=z*500+x
    roofs[i]=Math.max(roofs[i],u*a.y+v*b.y+(1-u-v)*c.y)
   }
  }
 })
 for(let i=0;i<111000;i++){
  if(ground[i]<-9000)continue
  for(let j=-1;j<=1;j++){
   for(let h=1;h<=55;h++){
    const x=Math.floor(i%500+.5-h*220/420),z=Math.floor(Math.floor(i/500)+.5+h*(130+j*18)/420)
    if(x<0||z>=222)break
    if(roofs[z*500+x]>ground[i]-211+h){shade[i]+=85;break}
   }
  }
 }
 return {roofs,shade}
}
// Software mode uses solver depths and estimated flow for colour and glints.
// It paints the ground mesh, without geometric water displacement.
export function tintWater(buf,frame,next,blend,flow,light,clock,rain,damp){
 for(let i=0;i<frame.length;i++){
  const o=4*i,h=(frame[i]+(next[i]-frame[i])*blend)*.0001
  if(h<.001){
   if(damp?.[i])buf.set([16,39,41,damp[i]],o)
   else buf[o+3]=0
   continue
  }
  const x=i%500,z=Math.floor(i/500)
  const deep=1-Math.exp(-15*h),shadow=1-(light?.shade[i]||0)*.00145
  const v=Math.min(1,Math.hypot(flow?.[2*i]||0,flow?.[2*i+1]||0))
  const u=flow?.[2*i]||0,w=flow?.[2*i+1]||0
  const wave=Math.sin(1.7*x+.7*z+clock*(1+v))+Math.cos(z*2.7-x*.52-clock*1.5)+
   .45*v*Math.sin((x*u+z*w)/Math.max(v,.001)-clock*3)
  const glint=(6+rain*14+v*12)*wave*wave*.5
  buf[o]=(65-47*deep+glint)*shadow
  buf[o+1]=(165-89*deep+glint)*shadow
  buf[o+2]=(185-75*deep+glint)*shadow
  buf[o+3]=Math.round(45+185*(1-Math.exp(-h*36)))
 }
}
