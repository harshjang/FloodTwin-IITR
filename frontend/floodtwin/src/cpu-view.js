import {Matrix4, Vector3} from 'three'

// Perspective-correct triangle rasterisation. Cache visibility and projected cell IDs
// between camera changes so storm playback needs only the colour pass.
export function cpuView(root){
 root.updateMatrixWorld(true)
 const batches=[]
 root.traverse(obj=>{
  if(!obj.isMesh||!(/^(terrain|bldg_|Link_|Building_returns)/.test(obj.name)))return
  const g=obj.geometry,p=g.attributes.position,idx=g.index.array
  const xyz=new Float32Array(3*p.count),pt=new Vector3()
  for(let i=0;i<p.count;i++)pt.fromBufferAttribute(p,i).applyMatrix4(obj.matrixWorld).toArray(xyz,3*i)
  const kind=obj.name==='terrain'?0:obj.name.endsWith('_roof')?1:2
  batches.push({kind,xyz,idx,projected:new Float64Array(xyz.length)})
 })
 batches.sort((a,b)=>a.kind-b.kind)
 if(!batches.length||batches[0].kind!==0)throw Error('No terrain mesh')
 const matrix=new Matrix4(),scratch=new Matrix4()
 let w=0,h=0,image,depth,cell,base,structures,withImage
 function project({kind,xyz,idx,projected:q},map,interior){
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
     depth[i]=inv
     const X=(xyz[a]*f+xyz[b]*g+xyz[c]*j)/inv,Z=(xyz[a+2]*f+xyz[b+2]*g+xyz[c+2]*j)/inv
     const index=Math.floor(Z)*500+Math.floor(X)
     cell[i]=kind?-2:index
     let R=205,G=216,B=203
     if(kind===2){
      const height=(xyz[a+1]*f+xyz[b+1]*g+xyz[c+1]*j)/inv
      const shade=light*Math.min(1,.76+height*.03)
      R=228*shade;G=222*shade;B=207*shade
     }else if(kind===1){R=247*light;G=244*light;B=235*light}
     else if(!interior[index]){R=153;G=172;B=168}
     else if(map){
      const o=4*(Math.floor(Z*map.height/222)*map.width+Math.floor(X*map.width/500))
      R=map.data[o];G=map.data[o+1];B=map.data[o+2]
     }
     base[i*4]=R;base[i*4+1]=G;base[i*4+2]=B;base[i*4+3]=255
    }
   }
  }
 }
 return {
  pick(x,y){return cell?.[Math.floor(y)*w+Math.floor(x)]??-1},
  render(ctx,camera,map,interior,overlay,buildings,markers){
   scratch.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
   if(!image||w!==ctx.canvas.width||h!==ctx.canvas.height||!matrix.equals(scratch)||structures!==buildings||withImage!==map){
    w=ctx.canvas.width;h=ctx.canvas.height;structures=buildings;withImage=map
    matrix.copy(scratch)
    depth=new Float64Array(w*h);cell=new Int32Array(w*h).fill(-1)
    image=ctx.createImageData(w,h);base=new Uint8ClampedArray(w*h*4)
    for(const batch of batches)if(!batch.kind||structures)project(batch,map,interior)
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
    if(Math.abs(p.z)>1)continue
    ctx.beginPath();ctx.arc((1+p.x)*w/2,(1-p.y)*h/2,5,0,Math.PI*2)
    ctx.fillStyle='#'+obj.material.color.getHexString();ctx.fill();ctx.strokeStyle='white';ctx.lineWidth=1.5;ctx.stroke()
   }
  }
 }
}
