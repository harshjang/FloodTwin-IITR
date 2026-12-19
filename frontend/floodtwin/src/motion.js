import {Vector3} from 'three'
export function motion(host){
 const c=document.createElement('canvas'),ctx=c.getContext('2d'),v=new Vector3()
 c.style.cssText='position:absolute;inset:0;pointer-events:none;width:100%;height:100%'
 host.append(c)
 let arrows=[],rain=0,inlets=[]
 function frame(flow,h,z,intensity,drains){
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
 function render(camera,t,playing,on,showRain){
  const w=host.clientWidth,h=host.clientHeight
  if(c.width!==w||c.height!==h){c.width=w;c.height=h}
  ctx.clearRect(0,0,w,h)
  if(on){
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
  if(playing&&showRain&&rain>0){
   ctx.strokeStyle='rgba(160,213,249,.52)';ctx.lineWidth=1;ctx.beginPath()
   for(let i=0;i<Math.min(950,rain*w*h/150000);i++){
    const x=(i*139.127+t*.053)%w,y=(i*713.33+t*(.55+i%7*.04))%h
    ctx.moveTo(x,y);ctx.lineTo(x+1,y+10)
   }
   ctx.stroke()
  }
 }
 return {frame,render}
}
