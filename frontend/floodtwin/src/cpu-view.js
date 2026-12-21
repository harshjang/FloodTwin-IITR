import {Matrix4, Vector3, Color} from 'three'

// Perspective-correct triangle rasterisation. Cache visibility and projected cell IDs
// between camera changes so storm playback needs only the colour pass.
export function cpuView(root,lightMap){
 root.updateMatrixWorld(true)
 const batches=[],maps=new Map()
 function pixels(map){
  if(!map?.image||typeof document==='undefined')return
  if(maps.has(map.image))return maps.get(map.image)
  const c=document.createElement('canvas'),img=map.image
  const scale=Math.min(1,2048/Math.max(img.width,img.height))
  c.width=Math.max(1,Math.round(img.width*scale));c.height=Math.max(1,Math.round(img.height*scale))
  const ctx=c.getContext('2d')
  ctx.drawImage(img,0,0,c.width,c.height)
  const data=ctx.getImageData(0,0,c.width,c.height)
  maps.set(map.image,data)
  return data
 }
 root.traverse(obj=>{
  if(!obj.isMesh)return
  const name=/^(terrain|bldg_|Link_|Building_returns|Canopy_|tree_trunks)/.test(obj.name)?obj.name:obj.parent?.name||''
  if(!/^(terrain|bldg_|Link_|Building_returns|Canopy_|tree_trunks)/.test(name))return
  const g=obj.geometry,p=g.attributes.position,idx=g.index.array
  const xyz=new Float32Array(3*p.count),pt=new Vector3()
  for(let i=0;i<p.count;i++)pt.fromBufferAttribute(p,i).applyMatrix4(obj.matrixWorld).toArray(xyz,3*i)
  const kind=name==='terrain'?0:/^(Canopy_|tree_trunks)/.test(name)?3:/_roof(?:_\d+)?$/.test(name)?1:2
  const uv=g.attributes.uv?.array,texture=kind&&uv?pixels(obj.material.map):null
  const attr=g.attributes.color,color=new Color(),rgb=kind?new Uint8ClampedArray(xyz.length):null
  if(kind)for(let i=0;i<p.count;i++){
   if(attr)color.fromBufferAttribute(attr,i).multiply(obj.material.color)
   else color.copy(obj.material.color)
   color.convertLinearToSRGB()
   rgb[3*i]=255*color.r;rgb[3*i+1]=255*color.g;rgb[3*i+2]=255*color.b
  }
  const cutoff=(obj.material.alphaTest||0)*255
  batches.push({rgb,uv,texture,cutoff,kind,xyz,idx,projected:new Float64Array(xyz.length)})
 })
 batches.sort((a,b)=>a.kind-b.kind)
 if(!batches.length||batches[0].kind!==0)throw Error('No terrain mesh')
 const matrix=new Matrix4(),scratch=new Matrix4()
 let w=0,h=0,image,depth,cell,base,structures,withImage,canopy
 function project({rgb,uv,texture,cutoff,kind,xyz,idx,projected:q},map,interior){
  const m=matrix.elements
  for(let i=0;i<xyz.length;i+=3){
   const x=xyz[i],y=xyz[i+1],z=xyz[i+2]
   const d=m[3]*x+m[7]*y+m[11]*z+m[15]
   const inv=d>.35?1/d:0
   q[i]=w*.5*(1+(m[0]*x+m[4]*y+m[8]*z+m[12])*inv)
   q[i+1]=h*.5*(1-(m[1]*x+m[5]*y+m[9]*z+m[13])*inv)
   q[i+2]=inv
  }
  for(let k=0;k<idx.length;k+=3){
   const a=idx[k]*3,b=idx[k+1]*3,c=idx[k+2]*3
   const da=q[a+2],db=q[b+2],dc=q[c+2]
   if(!(da&&db&&dc))continue
   const ax=q[a],ay=q[a+1],bx=q[b],by=q[b+1],cx=q[c],cy=q[c+1]
   const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx)-.5)),x1=Math.min(w-1,Math.floor(Math.max(ax,bx,cx)-.5))
   const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy)-.5)),y1=Math.min(h-1,Math.floor(Math.max(ay,by,cy)-.5))
   if(x1<x0||y1<y0)continue
   const den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
   if(Math.abs(den)<1e-9)continue
   const du=(by-cy)/den,dv=(cy-ay)/den,uy=(cx-bx)/den,vy=(ax-cx)/den
   let light=1
   if(kind){
    const u=xyz[b]-xyz[a],v=xyz[b+1]-xyz[a+1],s=xyz[b+2]-xyz[a+2]
    const l=xyz[c]-xyz[a],r=xyz[c+1]-xyz[a+1],t=xyz[c+2]-xyz[a+2]
    const nx=v*t-s*r,ny=s*l-u*t,nz=u*r-v*l
    light=.66+.34*Math.max(0,(-.5*nx+.8*ny+.31*nz)/(Math.hypot(nx,ny,nz)||1))
   }
   for(let y=y0;y<=y1;y++){
    let u=(x0+.5-cx)*du+(y+.5-cy)*uy,v=(x0+.5-cx)*dv+(y+.5-cy)*vy
    for(let x=x0;x<=x1;x++,u+=du,v+=dv){
     if(u< -1e-7||v< -1e-7||u+v>1.0000001)continue
     const f=u*da,g=v*db,j=(1-u-v)*dc,inv=f+g+j,i=y*w+x
     if(inv<=depth[i])continue
     let offset
     if(texture){
      const u=(uv[a/3*2]*f+uv[b/3*2]*g+uv[c/3*2]*j)/inv
      const v=(uv[a/3*2+1]*f+uv[b/3*2+1]*g+uv[c/3*2+1]*j)/inv
      offset=4*(Math.floor((v-Math.floor(v))*texture.height)*texture.width+Math.floor((u-Math.floor(u))*texture.width))
      if(texture.data[offset+3]<cutoff)continue
     }
     depth[i]=inv
     const X=(xyz[a]*f+xyz[b]*g+xyz[c]*j)/inv,Z=(xyz[a+2]*f+xyz[b+2]*g+xyz[c+2]*j)/inv
     const index=Math.floor(Z)*500+Math.floor(X)
     cell[i]=kind?-2:index
     let R=205,G=216,B=203
     if(kind){
      const height=(xyz[a+1]*f+xyz[b+1]*g+xyz[c+1]*j)/inv
      const shade=light*(kind===2?Math.min(1,.79+height*.03):1)/inv
      R=(rgb[a]*f+rgb[b]*g+rgb[c]*j)*shade
      G=(rgb[a+1]*f+rgb[b+1]*g+rgb[c+1]*j)*shade
      B=(rgb[a+2]*f+rgb[b+2]*g+rgb[c+2]*j)*shade
      if(texture){R*=texture.data[offset]/255;G*=texture.data[offset+1]/255;B*=texture.data[offset+2]/255}
     }
     else if(!interior[index]){R=153;G=172;B=168}
     else if(map){
      const o=4*(Math.floor(Z*map.height/222)*map.width+Math.floor(X*map.width/500))
      R=map.data[o];G=map.data[o+1];B=map.data[o+2]
     }
     if(!kind&&structures&&lightMap){
      const attenuation=1-(lightMap.shade[index]||0)*.00125
      R*=attenuation;G*=attenuation;B*=.1+.9*attenuation
     }
     base[i*4]=R;base[i*4+1]=G;base[i*4+2]=B;base[i*4+3]=255
    }
   }
  }
 }
 const mask=document.createElement('canvas')
 return {
  clip(canvas){
   if(!mask.width)return
   const g=canvas.getContext('2d')
   g.save();g.globalCompositeOperation='destination-out';g.drawImage(mask,0,0,canvas.width,canvas.height);g.restore()
  },
  pick(x,y){return cell?.[Math.floor(y)*w+Math.floor(x)]??-1},
  render(ctx,camera,map,interior,overlay,buildings,markers,trees=false){
   scratch.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
   if(!image||w!==ctx.canvas.width||h!==ctx.canvas.height||!matrix.equals(scratch)||structures!==buildings||canopy!==trees||withImage!==map){
    w=ctx.canvas.width;h=ctx.canvas.height;structures=buildings;canopy=trees;withImage=map
    matrix.copy(scratch)
    depth=new Float64Array(w*h);cell=new Int32Array(w*h).fill(-1)
    image=ctx.createImageData(w,h);base=new Uint8ClampedArray(w*h*4)
    for(const batch of batches)if(batch.kind===3?canopy:!batch.kind||structures)project(batch,map,interior)
    mask.width=w;mask.height=h
    const mc=mask.getContext('2d'),pixels=mc.createImageData(w,h)
    for(let i=0;i<cell.length;i++)if(cell[i]===-2)pixels.data[4*i+3]=255
    mc.putImageData(pixels,0,0)
   }
   const out=image.data
   out.set(base)
   for(let i=0;i<cell.length;i++){
    const o=cell[i]*4
    if(o<0||!overlay[o+3])continue
    const alpha=overlay[o+3]/255
    for(let c=0;c<3;c++)out[i*4+c]+=(overlay[o+c]-out[i*4+c])*alpha
   }
   ctx.resetTransform();ctx.putImageData(image,0,0)
   for(const obj of markers.children){
    const p=obj.position.clone().project(camera)
    if(Math.abs(p.z)>1||cell[Math.floor((1-p.y)*h/2)*w+Math.floor((1+p.x)*w/2)]===-2)continue
    ctx.beginPath();ctx.arc((1+p.x)*w/2,(1-p.y)*h/2,5,0,Math.PI*2)
    ctx.fillStyle='#'+obj.material.color.getHexString();ctx.fill();ctx.strokeStyle='white';ctx.lineWidth=1.5;ctx.stroke()
   }
  }
 }
}
