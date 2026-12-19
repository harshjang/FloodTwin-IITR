// Display-only velocity proxies. One byte per wet or dry cell and sample.
export function decodeFlow(bytes,k){
 const f=new Float32Array(222000)
 for(let i=0;i<111000;i++){
  const b=bytes[k*111000+i]
  if(!b)continue
  const angle=(b&15)*Math.PI/8,speed=.0005*2**((b>>4)-1)
  f[i*2]=speed*Math.cos(angle);f[i*2+1]=speed*Math.sin(angle)
 }
 return f
}
// Integrate short traces across hydraulically open faces only. A diagonal
// crossing must have both possible orthogonal routes through wetted cells.
export function traces(f,h,z,grid){
 if(!f||!grid)return []
 const lines=[],east=grid[4],south=grid[5]
 function open(i,j){
  return h[j]>=10&&z[j]>-9000&&(i===j||(Math.abs(j-i)===1?east:south)[Math.min(i,j)]>0)
 }
 for(let row=0;row<222;row+=4)for(let col=0;col<500;col+=4){
  let first=-1,best=0
  for(let r=row;r<Math.min(row+4,222);r++)for(let x=col;x<col+4;x++){
   const i=r*500+x,s=f[2*i]**2+f[2*i+1]**2
   if(h[i]>=15&&s>.000001&&s*h[i]>best){best=s*h[i];first=i}
  }
  if(first<0)continue
  let i=first,x=i%500+.5,y=Math.floor(i/500)+.5,prevX=0,prevY=0
  const points=[]
  for(let step=0;step<18;step++){
   const u=f[i*2],v=f[i*2+1],speed=Math.hypot(u,v)
   if(speed<.0005||u*prevX+v*prevY<0)break
   points.push([x,z[i]-211+h[i]/10000+.008,y])
   prevX=u;prevY=v
   const nx=x+.32*u/speed,ny=y+.32*v/speed
   if(nx<0||nx>=500||ny<0||ny>=222)break
   const dx=Math.floor(nx)-Math.floor(x),dy=(Math.floor(ny)-Math.floor(y))*500,j=i+dx+dy
   if(dx&&dy){
    if(!open(i,i+dx)||!open(i+dx,j)||!open(i,i+dy)||!open(i+dy,j))break
   }else if(!open(i,j))break
   x=nx;y=ny;i=j
  }
  if(points.length>=3)lines.push({points,seed:first*.618,speed:Math.hypot(f[first*2],f[first*2+1])})
 }
 return lines
}
