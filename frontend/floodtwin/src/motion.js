import {traces} from './stream.js'
import {Vector3,BufferGeometry,BufferAttribute,LineSegments,LineBasicMaterial} from 'three'
export function motion(host,scene){
 // 6950 traces x four segments, plus arrows and inlet rings.
 const xyz=new Float32Array(48000*6),geometry=new BufferGeometry()
 const positions=new BufferAttribute(xyz,3)
 geometry.setAttribute('position',positions)
 const streaks=new LineSegments(geometry,new LineBasicMaterial({color:0xdbfbff,transparent:true,depthTest:true,depthWrite:false}))
 streaks.visible=false;streaks.renderOrder=3;streaks.frustumCulled=false;streaks.raycast=()=>{}
 scene?.add(streaks)
 function spatial(t,playing,on,strength){
  let n=0
  const segment=(a,b)=>{if(n+6<=xyz.length){xyz.set(a,n);xyz.set(b,n+3);n+=6}}
  function ring(x,y,z,r){
   let prev=[x+r,y,z]
   for(let j=1;j<=32;j++){
    const a=j*Math.PI/16,next=[x+r*Math.cos(a),y,z+r*Math.sin(a)]
    segment(prev,next);prev=next
   }
  }
  if(surface){
   for(const {points,seed,speed} of lines){
    const phase=(seed+(playing?t*.001:0)*(.24+Math.min(1.6,Math.sqrt(speed)*3)))%1
    const end=Math.floor(phase*(points.length-2))+1
    for(let j=Math.max(1,end-3);j<=end;j++)segment(points[j-1],points[j])
   }
   if(surge)for(let i=0;i<3;i++)ring(surge.x,surge.y+.015,surge.z,(.22+((i/3+(playing?t*.00075:0))%1)*1.15)*Math.min(1,Math.sqrt(surge.rate/2)))
  }
  if(on){
   for(const [x,y,z] of inlets)ring(x,y,z,.65)
   for(const [x,y,z,dx,dz,speed] of arrows){
    const u=playing?((t*.001*Math.min(3,.35+speed*2)+x*.17)%1)-.5:0
    const pt=(a,b)=>[x+(u+a)*dx-b*dz,y,z+(u+a)*dz+b*dx]
    const tip=pt(.85,0)
    segment(pt(-.85,0),tip);segment(tip,pt(.25,.35));segment(tip,pt(.25,-.35))
   }
  }
  geometry.setDrawRange(0,n/3);positions.needsUpdate=true
  streaks.visible=n>0;streaks.material.opacity=(on?.92:.63)*strength
 }
 const c=document.createElement('canvas'),ctx=c.getContext('2d'),v=new Vector3()
 c.style.cssText='position:absolute;inset:0;pointer-events:none;width:100%;height:100%'
 host.append(c)
 let lines=[],surface=false,surge=null,pipes=null,arrows=[],rain=0,inlets=[]
 function frame(flow,h,z,intensity,drains,network=null,water=false,grid=null,spill=null){
  surface=water;surge=spill
  lines=surface?traces(flow,h,z,grid):[]
  pipes=network
  inlets=drains
  arrows=[];rain=intensity
  if(!flow)return
  for(let y=0;y<222;y+=9)for(let x=0;x<500;x+=9){
   let i=-1,best=.00001
   for(let b=y;b<Math.min(y+9,222);b++)for(let a=x;a<Math.min(x+9,500);a++){
    const j=b*500+a,s=(flow[2*j]**2+flow[2*j+1]**2)*h[j]
    if(h[j]>=30&&s>best){i=j;best=s}
   }
   if(i<0)continue
   const dx=flow[2*i],dy=flow[2*i+1],speed=Math.hypot(dx,dy)
   arrows.push([i%500+.5,z[i]-211+h[i]/10000+.12,Math.floor(i/500)+.5,dx/speed,dy/speed,speed])
  }
 }
 function render(camera,t,playing,on,showRain,strength=1){
  const depthView=scene&&camera.isPerspectiveCamera
  streaks.visible=false
  if(depthView)spatial(t,playing,on,strength)
  const w=host.clientWidth,h=host.clientHeight
  if(c.width!==w||c.height!==h){c.width=w;c.height=h}
  ctx.clearRect(0,0,w,h)
  if(surface&&!depthView&&strength){
   ctx.save()
   ctx.lineCap='round'
   for(const {points,seed,speed} of lines){
    const phase=(seed+(playing?t*.001:0)*(.24+Math.min(1.6,Math.sqrt(speed)*3)))%1
    const end=Math.floor(phase*(points.length-2))+1
    const start=Math.max(0,end-4)
    v.set(...points[start]).project(camera)
    if(Math.abs(v.x)>1.1||Math.abs(v.y)>1.1||Math.abs(v.z)>1)continue
    const x=(1+v.x)*w*.5,y=(1-v.y)*h*.5
    ctx.beginPath();ctx.moveTo(x,y)
    for(let j=start+1;j<=end;j++){
     v.set(...points[j]).project(camera);ctx.lineTo((1+v.x)*w*.5,(1-v.y)*h*.5)
    }
    if(Math.hypot(x-(1+v.x)*w*.5,y-(1-v.y)*h*.5)<2)continue
    ctx.globalAlpha=Math.sin(phase*Math.PI)*.64*strength
    ctx.strokeStyle='#dcfcff';ctx.lineWidth=1.3;ctx.stroke()
   }
   if(surge){
    const {x,y,z,rate}=surge
    ctx.globalAlpha=strength
    for(let ring=0;ring<3;ring++){
     const f=(ring/3+(playing?t*.00075:0))%1
     const radius=(.22+f*1.15)*Math.min(1,Math.sqrt(rate/2))
     ctx.beginPath()
     for(let j=0;j<=28;j++){
      const theta=j*Math.PI/14
      v.set(x+radius*Math.cos(theta),y+.015,z+radius*Math.sin(theta)).project(camera)
      const px=(1+v.x)*w*.5,py=(1-v.y)*h*.5
      if(j)ctx.lineTo(px,py);else ctx.moveTo(px,py)
     }
     ctx.lineWidth=1.6;ctx.strokeStyle='rgba(240,255,255,'+(.8*(1-f))+')';ctx.stroke()
    }
   }
   ctx.restore()
  }
  if(pipes){
   const {hub,links,m,previous,ground}=pipes
   const project=i=>{
    v.set(i%500+.5,ground[i]-211-1.2,Math.floor(i/500)+.5).project(camera)
    return Math.abs(v.z)>1?null:[(v.x+1)*w/2,(1-v.y)*h/2]
   }
   const dest=project(hub)
   if(dest){
    ctx.save();ctx.lineCap='round'
    for(const {i} of links){
     const start=project(i)
     if(!start)continue
     const pct=m['fill_'+i+'_pct']||0
     ctx.beginPath();ctx.moveTo(...start);ctx.lineTo(...dest)
     ctx.strokeStyle='#142f3e';ctx.lineWidth=6;ctx.stroke()
     ctx.strokeStyle=pct>=85?'#ff6551':pct>=50?'#ffc556':'#3ed5cf'
     ctx.lineWidth=3;ctx.stroke()
     ctx.beginPath();ctx.arc(...start,5,0,2*Math.PI)
     ctx.fillStyle=ctx.strokeStyle;ctx.fill();ctx.strokeStyle='#142f3e';ctx.lineWidth=1.5;ctx.stroke()
     const q=m['branch_'+i+'_ls']
     if(playing&&pct>.01&&(q==null||Math.abs(q)>.01)){
      const phase=(t/2000+i*.19)%1,u=q<0?1-phase:phase
      ctx.beginPath();ctx.arc(start[0]+u*(dest[0]-start[0]),start[1]+u*(dest[1]-start[1]),2.6,0,2*Math.PI)
      ctx.fillStyle=q<0?'#ffbc75':'white';ctx.fill()
     }
    }
    const [x,y]=dest
    ctx.fillStyle='#152c39';ctx.fillRect(x-7,y-7,14,14);ctx.fillStyle='white';ctx.fillRect(x-4,y-4,8,8)
    if(m.surcharge_m3>(previous.surcharge_m3||0)){
     ctx.beginPath();ctx.arc(x,y,playing?11+10*(t/850%1):16,0,2*Math.PI)
     ctx.strokeStyle='#ff5628';ctx.lineWidth=4;ctx.stroke()
    }
    ctx.restore()
   }
  }
  if(on&&!depthView){
   ctx.save();ctx.globalAlpha=strength
   for(const [x,y,z] of inlets){
    v.set(x,y,z).project(camera)
    if(v.z>1||v.z< -1)continue
    ctx.strokeStyle='#f68125';ctx.lineWidth=2
    ctx.beginPath();ctx.arc((v.x+1)*w/2,(1-v.y)*h/2,playing?12-9*((t/950)%1):9,0,2*Math.PI);ctx.stroke()
   }
   const occupied=new Set()
   for(const [x,y,z,dx,dz,speed] of arrows){
    v.set(x,y,z).project(camera)
    if(v.z>1||v.z< -1||Math.abs(v.x)>1||Math.abs(v.y)>1)continue
    const u=(v.x+1)*w/2,b=(1-v.y)*h/2,key=Math.floor(u/27)+10000*Math.floor(b/24)
    if(occupied.has(key))continue
    occupied.add(key)
    v.set(x+dx,y,z+dz).project(camera)
    const phase=playing?((t*.001*Math.min(3,.35+speed*2)+x*.17)%1)-.5:0
    ctx.save();ctx.translate(u,b);ctx.rotate(Math.atan2((1-v.y)*h/2-b,(1+v.x)*w/2-u))
    ctx.translate(phase*9,0);ctx.beginPath();ctx.moveTo(-5,0);ctx.lineTo(5,0);ctx.lineTo(1,-3);ctx.moveTo(5,0);ctx.lineTo(1,3)
    ctx.lineWidth=3;ctx.strokeStyle='#063854bd';ctx.stroke();ctx.lineWidth=1.35;ctx.strokeStyle='#fff';ctx.stroke();ctx.restore()
   }
  }
  if(on&&!depthView)ctx.restore()
  if(playing&&showRain&&rain>0){
   ctx.strokeStyle='rgba(160,213,249,.52)';ctx.lineWidth=1;ctx.beginPath()
   for(let i=0;i<Math.min(950,rain*w*h/150000);i++){
    const x=(i*139.127+t*.053)%w,y=(i*713.33+t*(.55+i%7*.04))%h
    ctx.moveTo(x,y);ctx.lineTo(x+1,y+10)
   }
   ctx.stroke()
  }
 }
 return {frame,render,canvas:c}
}
