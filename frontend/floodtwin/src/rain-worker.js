// Local inertial surface discharge at a 1 m face. Prior discharge is the
// actual donor-limited transfer. Semi-implicit Manning friction.
function inertial(q,width,n,h,dh,dt){
 const u=q/width
 return width*(u+9.81*h*dh*dt)/(1+9.81*dt*n*n*Math.abs(u)/(h*h*Math.cbrt(h)))
}
// Saint-Venant finite volumes on equal-area box branches. A narrow vertical
// slot above the crown represents pressure. Pressure integral per unit density.
function pressure(A,F,B,S,D){
 const extra=Math.max(0,A-F),wet=A-extra
 return 9.81*(.5*wet*wet/B+extra*(F+.5*extra)/S)
}
function wavePipe(length,D,grade,maxDx=5,manning=.013){
 const F=Math.PI*D*D/4,B=F/D,S=9.81*F/225
 const m=Math.max(2,Math.ceil(length/maxDx)),dx=length/m
 const A=new Float64Array(m),Q=A.slice(),fa=new Float64Array(m+1),fq=fa.slice()
 const depth=x=>x<=F?x/B:D+(x-F)/S
 const area=h=>h<=D?h*B:F+(h-D)*S
 const u=(a,q)=>a>1e-9?q/a:0
 const speed=(a,q)=>Math.abs(u(a,q))+Math.sqrt(9.81*a/(a<F?B:S))
 let reverse=0,net=0
 return {A,Q,dx,F,depth,area,
  room(){return Math.max(0,(F-A[0])*dx)},
  add(x){A[0]+=x/dx},
  volume(){let v=0;for(const a of A)v+=a*dx;return v},
  limit(head){
   let c=Math.max(15,speed(area(head),0))
   for(let j=0;j<m;j++)c=Math.max(c,speed(A[j],Q[j]))
   return .38*dx/c
  },
  step(dt,head,available){
   // Closed upstream wall. Downstream boundary is a stage reservoir.
   fa[0]=0;fq[0]=pressure(A[0],F,B,S,D)
   for(let j=1;j<=m;j++){
    const l=A[j-1],r=j<m?A[j]:area(head),ql=Q[j-1],qr=j<m?Q[j]:0
    const c=Math.max(speed(l,ql),speed(r,qr))
    fa[j]=.5*(ql+qr-c*(r-l))
    fq[j]=.5*(ql*u(l,ql)+qr*u(r,qr)+pressure(l,F,B,S,D)+pressure(r,F,B,S,D)-c*(qr-ql))
   }
   if(fa[m]*dt < -available)fa[m]=-available/dt
   for(let j=0;j<m;j++){
    const a=A[j]+dt/dx*(fa[j]-fa[j+1])
    if(!Number.isFinite(a)||a < -1e-10)throw Error('Pipe step unstable. Reduce the slope or loading.')
    let q=Q[j]+dt/dx*(fq[j]-fq[j+1])+9.81*A[j]*grade*dt
    A[j]=Math.max(0,a)
    const radius=a<F?a/(B+2*a/B):D/4
    Q[j]=a<=1e-9?0:2*q/(1+Math.sqrt(1+4*dt*9.81*manning**2*Math.abs(q)/(a*radius**(4/3))))
   }
   const dv=fa[m]*dt
   reverse+=Math.max(0,-dv);net+=dv
   return dv
  },
  read(span){
   const r={reverse,ls:net*1000/span};net=0;return r
  }
 }
}
// Scenario-only subsurface models. All volumes in cubic metres, lengths in metres.
function groundwater(cfg,cells,count,a,z,left,right,faces,inf,frames,record){
 const sy=cfg.yieldPct/100,initial=cfg.tableCm/100,rate=cfg.recharge/3600000
 const store=array(),space=array(),head=array(),exchange=array()
 const map=record?new Uint8Array((frames+1)*N):null
 let incoming=0,returned=0,elapsed=0,base=0
 for(let k=0;k<count;k++){
  const i=cells[k]
  space[i]=sy*a[i];store[i]=(3-initial)*space[i];base+=store[i]
  if(map)map[i]=Math.round(initial*100/2)+1
 }
 return {
  limit(i){return Math.max(0,3*space[i]-store[i])},
  absorb(i,x){store[i]+=x},
  advance(dt,finish,v){
   elapsed+=dt
   if(elapsed<5&&!finish)return
   // Saturated flow over the open-cell graph. Unit face spacing,
   // constant effective transmissivity 0.00002 m²/s, closed outer edge.
   for(let k=0;k<count;k++){
    const i=cells[k],r=rate*elapsed*a[i]
    incoming+=r;store[i]+=r
    head[i]=z[i]-3+store[i]/space[i];exchange[i]=0
   }
   for(let f=0;f<faces;f++){
    const i=left[f],j=right[f],delta=head[i]-head[j]
    const donor=delta>0?i:j
    const q=Math.min(.00002*elapsed*Math.abs(delta),.2*store[donor],.2*Math.min(space[i],space[j])*Math.abs(delta))*Math.sign(delta)
    exchange[i]-=q;exchange[j]+=q
   }
   for(let k=0;k<count;k++){
    const i=cells[k];store[i]+=exchange[i]
    if(inf[i]<=0)continue
    const spill=Math.max(0,(store[i]-space[i]*(3+v[i]/a[i]))/(1+sy))
    store[i]-=spill;v[i]+=spill;returned+=spill
   }
   elapsed=0
  },
  sample(frame){
   let total=0,saturated=0
   for(let k=0;k<count;k++){
    const i=cells[k],below=3-store[i]/space[i]
    total+=store[i]
    if(below<=1e-8)saturated+=a[i]
    if(map)map[frame*N+i]=1+Math.round(Math.max(0,below)*50)
   }
   return {groundwater_change_m3:total-base,recharge_m3:incoming,seepage_m3:returned,saturated_m2:saturated}
  },map
 }
}
function underground(cfg,inlets,z,section,full,a,east,south){
 const hub=inlets.reduce((x,y)=>z[x]<=z[y]?x:y)
 const branches=inlets.map(i=>{
  const length=Math.max(5,Math.hypot(i%W-hub%W,Math.floor(i/W)-Math.floor(hub/W)))
  return {i,length,capacity:length*section,volume:0,wave:cfg.dynamic?wavePipe(length,cfg.diameter/1000,cfg.gradient/1000):null}
 })
 const slots=new Map(branches.map(b=>[b.i,b]))
 // A hypothetical finite grate and its open apron. No diagonal transport.
 const apron=[{i:hub,width:1,received:0}]
 for(const [i,width] of [[hub-1,east[hub-1]],[hub+1,east[hub]],[hub-W,south[hub-W]],[hub+W,south[hub]]]){
  if(width>0&&a[i]>0&&Math.abs(i%W-hub%W)<=1)apron.push({i,width,received:0})
 }
 const widthSum=apron.reduce((s,r)=>s+r.width,0)
 const shaft=.5,opening=.62*section*(1-(cfg.clog??0)/100)
 let sump=0,spill=0,discharged=0,peak=0,first=-1,elapsed=0,prev=0,prevTime=0
 return {
  hub,links:branches.map(({i,length,capacity})=>({i,length,capacity})),apron:apron.map(r=>r.i),
  admit(i,request){
   if(i===hub&&sump>=cfg.sump)return 0
   const b=slots.get(i)
   if(b.wave){
    const x=Math.min(request,b.wave.room())
    b.wave.add(x);return x
   }
   const take=Math.min(request,Math.max(0,b.capacity-b.volume))
   b.volume+=take
   return take
  },
  advance(dt,v){
   if(!cfg.dynamic)return this.step(dt,v)
   let left=dt
   for(let sub=0;left>1e-10;sub++){
    if(sub>2000)throw Error('Pipe time step collapsed')
    const head=cfg.diameter/1000*Math.min(1,sump/cfg.sump)+Math.max(0,sump-cfg.sump)/shaft
    let ds=left
    for(const b of branches)ds=Math.min(ds,b.wave.limit(head))
    this.step(ds,v,head);left-=ds
   }
   for(const b of branches)b.volume=b.wave.volume()
  },
  step(dt,v,stage){
   elapsed+=dt
   const excess=Math.max(0,sump-cfg.sump)/shaft
   if(cfg.dynamic){
    // Share the available reverse-flow volume independently of branch order.
    const share=sump/branches.length
    for(const b of branches)sump+=b.wave.step(dt,stage,share)
    sump=Math.max(0,sump)
   }else for(const b of branches){
    const fall=Math.max(.001,b.length*cfg.gradient/1000)
    const drive=Math.max(0,fall+v[b.i]/a[b.i]-excess)
    const rate=full*Math.min(1,Math.sqrt(drive/fall))
    const dv=b.volume*(1-Math.exp(-dt*rate/b.capacity))
    b.volume-=dv;sump+=dv
   }
   const out=Math.min(sump,cfg.outfall*dt/1000)
   discharged+=out;sump-=out
   if(sump<=cfg.sump)return
   // Pressure storage above the rim. Use a common starting head for all
   // receivers. Bound each share by its own head equalisation volume.
   const head=(sump-cfg.sump)/shaft
   let total=0
   for(const r of apron){
    const i=r.i,share=r.width/widthSum
    const drop=Math.max(0,head-Math.max(0,z[i]-z[hub]+v[i]/a[i]))
    const dv=Math.min(dt*opening*share*Math.sqrt(19.62*drop),drop/(1/(share*shaft)+1/a[i]))
    r.received+=dv;v[i]+=dv;total+=dv
   }
   if(total>0&&first<0)first=elapsed
   peak=Math.max(peak,total*1000/dt)
   spill+=total;sump-=total
  },
  sample(){
   const avg=(spill-prev)*1000/(elapsed-prevTime)
   const extra={}
   if(cfg.dynamic){
    extra.backflow_m3=0
    for(const b of branches){
     const x=b.wave.read(elapsed-prevTime)
     extra.backflow_m3+=x.reverse
     extra['branch_'+b.i+'_ls']=x.ls
    }
   }
   prev=spill;prevTime=elapsed
   return {...extra,pipe_storage_m3:branches.reduce((s,b)=>s+b.volume,0),junction_m3:sump,
    excess_head_m:Math.max(0,sump-cfg.sump)/shaft,spill_mean_ls:avg,spill_peak_ls:peak,first_spill_s:first,
    surcharge_m3:spill,outfall_m3:discharged,...Object.fromEntries(apron.map(r=>['spill_'+r.i+'_m3',r.received])),
    ...Object.fromEntries(branches.map(b=>['fill_'+b.i+'_pct',100*b.volume/b.capacity]))}
  }
 }
}
// One-metre diffusive wave model. Raster order matches browser_domain.py.
const N=111000, W=500, array=()=>new Float64Array(N)
function layout(cfg,eligible,presets){
 if(!cfg.points.length)return presets
 const layers=[array(),array(),array()],used=new Uint8Array(N)
 for(const [kind,i] of cfg.points){
  if(!(eligible[i]&kind))throw Error('Ineligible site')
  const radius={1:0,2:12,4:6}[kind]
  for(let dy=-radius;dy<=radius;dy++)for(let dx=-radius;dx<=radius;dx++){
   const j=i+dy*W+dx
   if(i%W+dx<0||i%W+dx>=W||dx*dx+dy*dy>radius*radius||!(eligible[j]&kind))continue
   if(used[j])throw Error('Overlapping zones')
   used[j]=1
   layers[Math.log2(kind)][j]=1
  }
 }
 return layers
}
function simulate(cfg,domain,mask,record){
 const start=performance.now()
 const [z,a,rough,soilRate,east,south,b,catchment,road,d,p,t,eligible]=domain
 const [drains,paving,tanks]=layout(cfg,eligible,[d,p,t])
 const {rate,minutes,soil,pattern,budget,extra,capacity}=cfg
 const duration=minutes*60,recession=(cfg.recovery??5)*60,depth=cfg.depth/100
 const diameter=(cfg.diameter??150)/1000,section=Math.PI*diameter**2/4
 const full=section*(diameter/4)**(2/3)*Math.sqrt((cfg.gradient??5)/1000)/.013
 const tail=(cfg.tail??0)/1000,shared=cfg.trunk!=null&&!!(mask&1)
 const suction=(cfg.suction??20)/1000
 const available=(1-(cfg.clog||0)/100)
 const n=rough.slice(),rain=array(),inf=array(),drain=array(),cap=array()
 let credits=0,area=0
 const cells=new Int32Array(N)
 let count=0
 for(let i=0;i<N;i++)if(a[i]>0){
  cells[count++]=i
  area+=a[i]
  const paved=mask&2?paving[i]*road[i]:0
  if(mask&1&&drains[i]){drain[i]=Math.min(capacity/1000,(cfg.pipe||cfg.network)?full:Infinity)*available;credits+=5}
  if(mask&4)cap[i]=tanks[i]*depth*a[i]
  credits+=paved*.05+cap[i]*2
  n[i]=Math.fround((n[i]+paved*.009)*(cfg.roughScale??1))
  inf[i]=a[i]*Math.fround(soilRate[i]+paved*extra)*[1.75,1,.25][soil]*(cfg.infiltrationScale??1)/3600000
  rain[i]=catchment[i]/3600000*(cfg.series?1:rate)
 }
 if(credits>budget+1e-6)throw Error('Insufficient budget')
 // Store each shared face once. Limit flux using both open cell areas.
 const left=new Int32Array(2*N),right=left.slice()
 const weights=new Float64Array(2*N),limits=weights.slice(),sill=weights.slice(),flux=weights.slice()
 const widths=weights.slice(),resistance=weights.slice()
 let faces=0
 function face(i,j,width){
  if(!width||!(a[j]>0))return
  widths[faces]=width;resistance[faces]=.5*(n[i]+n[j])
  left[faces]=i;right[faces]=j
  weights[faces]=2*width/(n[i]+n[j])
  limits[faces]=.24/(1/a[i]+1/a[j])
  sill[faces++]=Math.max(z[i],z[j])
 }
 for(let k=0;k<count;k++){
  const i=cells[k]
  face(i,i+1,east[i]);face(i,i+W,south[i])
 }
 const inlets=Array.from(cells.subarray(0,count)).filter(i=>drain[i]>0)
 const volumes=array(),pending=array()
 const v=array(),st=array(),eta=array(),out=array(),boundary=array()
 // Coarsen only the reporting cadence for long storms. Always split at forcing changes.
 const cadence=minutes<=60?30:minutes<=180?120:300
 const ends=new Set([duration,duration+recession])
 for(let t=cadence;t<duration+recession;t+=cadence){
  if(t<=duration+300||t%Math.max(120,cadence)===0)ends.add(t)
 }
 if(pattern)ends.add(duration/2)
 if(cfg.series)for(const row of cfg.series)ends.add(row[0])
 const times=[...ends].sort((a,b)=>a-b),frames=times.length,metrics=[]
 const gw=cfg.aquifer?groundwater(cfg,cells,count,a,z,left,right,faces,inf,frames,record&&mask===cfg.mask):null
 const net=cfg.network&&inlets.length?underground(cfg,inlets,z,section,full,a,east,south):null
 // Time integrated, limited face transfers. Retain a compact direction/speed
 // sample only for the displayed member of a comparison.
 const flow=record&&mask===cfg.mask?new Uint8Array((frames+1)*N):null
 const fx=array(),fz=array(),wetTime=array()
 const absorbed=array(),initial=(cfg.initial||0)/1000
 let initialVolume=0
 for(let k=0;k<count;k++){const i=cells[k];v[i]=initial*a[i];initialVolume+=v[i]}
 const buf=new Uint16Array(record?(frames+1)*N:0)
 if(record)for(let k=0;k<count;k++)buf[cells[k]]=Math.round(initial*10000)
 function soilLoss(i,supply,dt){
    // Optional exponential decline to 25% of the chosen capacity after cumulative infiltration.
    const f=cfg.decay?.25+.75*Math.exp(-absorbed[i]/.015):1
    let potential=inf[i]*dt*f
    if(cfg.green&&potential>0&&supply>0){
     // Green-Ampt capacity integrated with midpoint cumulative depth.
     // Solve x = K dt (1 + A/(F + x/2)) for the positive root.
     const kdt=inf[i]*dt/a[i],F=absorbed[i],B=F-kdt*.5
     const C=2*kdt*(F+suction)
     potential=a[i]*C/(Math.sqrt(B*B+C)+B)
    }
    return Math.min(supply,potential,gw?gw.limit(i):Infinity)
 }
 let steps=0,total=0,infil=0,removed=0,escaped=0,released=0
 for(let frame=1;frame<=frames;frame++){
  const end=times[frame-1],span=end-(times[frame-2]||0),early=end<=duration/2
  const factor=end>duration?0:cfg.series?cfg.series.find(row=>row[0]>=end)[1]:!pattern?1:early===(pattern===1)?1.5:.5
  for(let time=0;time<span-1e-9;steps++){
   let dt=Math.min(.5,span-time),peak=1e-9
   for(let k=0;k<count;k++){
    const i=cells[k]
    peak=Math.max(peak,(v[i]+rain[i]*factor*dt)/a[i])
   }
   dt=Math.min(dt,(cfg.momentum?.32:.45)/Math.sqrt(9.81*peak))
   // Allocate simultaneous requests proportionally, independent of inlet order.
   if(shared){
    let demand=0
    for(const i of inlets){
     const before=v[i]+rain[i]*factor*dt,supply=before-soilLoss(i,before,dt)
     const head=(cfg.pipe||cfg.network)?available*.62*section*Math.sqrt(19.62*supply/a[i]):Infinity
     pending[i]=Math.min(supply,drain[i]*dt,head*dt)
     demand+=pending[i]
    }
    const scale=demand>0?Math.min(1,cfg.trunk*dt/1000/demand):0
    for(const i of inlets)pending[i]*=scale
   }
   for(let k=0;k<count;k++){
    const i=cells[k],r=rain[i]*factor*dt
    total+=r;v[i]+=r
    const loss=soilLoss(i,v[i],dt)
    if(cfg.decay||cfg.green)absorbed[i]+=loss/a[i]
    if(gw)gw.absorb(i,loss)
    infil+=loss;v[i]-=loss
    const headLimit=(cfg.pipe||cfg.network)&&drain[i]?available*.62*section*Math.sqrt(19.62*v[i]/a[i]):Infinity
    const request=Math.min(v[i],drain[i]*dt,headLimit*dt,shared?pending[i]:Infinity)
    const take=net&&request>0?net.admit(i,request):request
    removed+=take;v[i]-=take;if(take>0)volumes[i]+=take
    const release=Math.min(st[i],cap[i]/7200*dt)
    released+=release;st[i]-=release
    const fill=Math.min(v[i],Math.max(0,cap[i]-st[i]))
    st[i]+=fill;v[i]-=fill
    const h=v[i]/a[i]
    if(flow)wetTime[i]+=h*dt
    eta[i]=z[i]+h
    out[i]=boundary[i]=b[i]?(cfg.outlet??100)/100*b[i]*h**(5/3)*Math.sqrt(Math.max(0,h-tail))/n[i]:0
   }
   for(let f=0;f<faces;f++){
    const i=left[f],j=right[f],h=Math.max(eta[i],eta[j])-sill[f]
    if(h<1e-8){flux[f]=0;continue}
    const delta=eta[i]-eta[j],s=Math.abs(delta)
    if(cfg.momentum){
     // Small cut cells require extra damping. Bound face speed by the
     // local gravity-wave speed and limit storage removal below.
     const bound=widths[f]*h*Math.sqrt(9.81*h)
     const q=inertial(flux[f],widths[f],resistance[f],h,delta,dt)
     flux[f]=Math.min(bound,Math.max(-bound,q))
     out[flux[f]<0?j:i]+=Math.abs(flux[f])
     continue
    }
    const q=Math.min(weights[f]*h*Math.cbrt(h*h)*Math.sqrt(s),limits[f]*s/dt)
    flux[f]=delta<0?-q:q
    out[delta<0?j:i]+=q
   }
   // Scale all withdrawals from each donor together before transferring.
   for(let k=0;k<count;k++){
    const i=cells[k]
    out[i]=out[i]>0?Math.min(dt,v[i]/out[i]):dt
   }
   for(let f=0;f<faces;f++){
    const i=left[f],j=right[f],q=flux[f],dv=q*out[q<0?j:i]
    if(cfg.momentum)flux[f]=dv/dt
    v[i]-=dv;v[j]+=dv
    if(flow){
     const vec=j===i+1?fx:fz
     vec[i]+=dv;vec[j]+=dv
    }
   }
   for(let k=0;k<count;k++){
    const i=cells[k],dv=boundary[i]*out[i]
    escaped+=dv;v[i]-=dv
    if(!(v[i]>=-1e-12)||!Number.isFinite(v[i]))throw Error('Invalid volume')
    if(v[i]<0)v[i]=0
   }
   if(net)net.advance(dt,v)
   if(gw)gw.advance(dt,time+dt>=span-1e-9,v)
   time+=dt
  }
  let wet=0,max=0,surface=0,stored=0,roads=0
  for(let k=0;k<count;k++){
   const i=cells[k],h=v[i]/a[i]
   if(flow){
    const speed=wetTime[i]>0?Math.hypot(fx[i],fz[i])/(2*wetTime[i]):0
    if(h>=.001&&speed>=.0005){
     const angle=Math.round(Math.atan2(fz[i],fx[i])*8/Math.PI)&15
     const level=Math.min(15,Math.max(1,Math.round(1+Math.log2(speed/.0005))))
     flow[frame*N+i]=16*level+angle
    }
    fx[i]=fz[i]=wetTime[i]=0
   }
   if(h>=.05)wet+=a[i]
   if(Math.fround(h)>=Math.fround(.05))roads+=road[i]
   max=Math.max(max,h);surface+=v[i];stored+=st[i]
   if(record){
    const x=Math.fround(Math.fround(h)*10000),lo=Math.floor(x)
    buf[frame*N+i]=x-lo===.5?lo+(lo&1):Math.round(x)
   }
  }
  const subsurface={...gw?.sample(frame),...net?.sample()}
  const soilNet=gw?subsurface.groundwater_change_m3-subsurface.recharge_m3:infil
  const pipeNet=net?subsurface.outfall_m3+subsurface.pipe_storage_m3+subsurface.junction_m3:removed
  const error=initialVolume+total-soilNet-pipeNet-escaped-released-surface-stored
  if(!Number.isFinite(error)||Math.abs(soilNet-infil+(subsurface.seepage_m3||0))>1e-5||Math.abs(pipeNet-removed+(subsurface.surcharge_m3||0))>1e-5)throw Error('Subsurface balance failed')
  if(Math.abs(error)>Math.max(1e-7,total*.001)||max>=6.55)throw Error('Simulation outside model limits')
  metrics.push({time_s:end,...subsurface,...Object.fromEntries(inlets.map(i=>['inlet_'+i+'_m3',volumes[i]])),initial_m3:initialVolume,rain_rate_mm_h:factor*(cfg.series?1:rate),wet_area_m2:wet,max_depth_m:max,surface_m3:surface,storage_m3:stored,rain_m3:total,infiltration_m3:infil,drain_m3:removed,boundary_m3:escaped,release_m3:released,residual_m3:error,road_m2:roads})
  postMessage({progress:(mask?'Plan':'Baseline')+' · '+Math.round(frame*100/frames)+'%'})
 }
 const highest=key=>Math.max(...metrics.map(m=>Math.abs(m[key])))
 const startMetrics={initial_m3:initialVolume,wet_area_m2:initial>=.05?area:0,max_depth_m:initial,surface_m3:initialVolume,road_m2:initial>=.05?road.reduce((s,v,i)=>s+(a[i]?v:0),0):0}
 const summary={...cfg,pipeLimitLs:(cfg.pipe||cfg.network)?full*1000:null,start:startMetrics,name:'runBrowser'+mask,tag:'1m',mask,credits,duration,recession,depth,steps,area,dt:.5,adaptive:true,runtime:(performance.now()-start)/1000,peak:Math.max(startMetrics.wet_area_m2,highest('wet_area_m2')),maximum:Math.max(initial,highest('max_depth_m')),volume:Math.max(initialVolume,highest('surface_m3')),residual:highest('residual_m3')}
 return {result:{metrics,summary,network:net?{hub:net.hub,links:net.links,apron:net.apron}:null},buffer:buf.buffer,flow:flow?.buffer,waterTable:gw?.map?.buffer}
}
self.onmessage=async({data:cfg})=>{
 try{
  if(!Number.isInteger(cfg.minutes)||cfg.minutes<1||cfg.minutes>360||!(cfg.rate>=0&&cfg.rate<=150))throw Error('Check storm settings')
  if(cfg.series&&(!Array.isArray(cfg.series)||!cfg.series.length||cfg.series.length>360||cfg.series.at(-1)[0]!==cfg.minutes*60||cfg.series.some(([end,r],i)=>!Number.isInteger(end)||end<=(cfg.series[i-1]?.[0]||0)||!Number.isFinite(r)||r<0||r>150)))throw Error('Invalid rainfall series')
  if(![cfg.initial??0,cfg.clog??0,cfg.outlet??100].every(x=>Number.isFinite(x)&&x>=0&&x<=100))throw Error('Invalid drainage or water setting')
  if(![5,15,30,60].includes(cfg.recovery??5)||!(Number.isFinite(cfg.tail??0)&&(cfg.tail??0)>=0&&(cfg.tail??0)<=500)||
     !(Number.isFinite(cfg.trunk??0)&&(cfg.trunk??0)>=0&&(cfg.trunk??0)<=2000)||
     !(Number.isFinite(cfg.suction??20)&&(cfg.suction??20)>=0&&(cfg.suction??20)<=150)||cfg.green&&cfg.decay)throw Error('Check recovery, soil and outlet settings')
  function bounded(v,min,max){return Number.isFinite(v)&&v>=min&&v<=max}
  if(cfg.aquifer&&(!bounded(cfg.tableCm,0,250)||!bounded(cfg.yieldPct,5,40)||!bounded(cfg.recharge,0,25)))throw Error('Check groundwater settings')
  if(cfg.network&&(!(cfg.mask&1)||!bounded(cfg.sump,.1,100)||!bounded(cfg.outfall,0,500)||!bounded(cfg.diameter,50,2000)||!bounded(cfg.gradient,.1,100)))throw Error('Select stormwater inlets and check underground pipe settings')
  if(cfg.dynamic&&!cfg.network)throw Error('Select a pipe network first')
  const response=await fetch('domain.dat')
  if(!response.ok)throw Error('Could not load campus grid')
  const bytes=await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  if(bytes.byteLength!==13*N*8)throw Error('Incomplete grid')
  const domain=Array.from({length:13},(_,i)=>new Float64Array(bytes,i*N*8,N))
  const baseline=simulate(cfg,domain,0,true)
  const selected=cfg.mask?simulate(cfg,domain,cfg.mask,true):baseline
  const reference=cfg.mask?baseline.buffer:null
  const waterTable=selected.waterTable
  postMessage({base:baseline.result,run:selected.result,buffer:selected.buffer,reference,waterTable,flow:selected.flow},[selected.buffer,reference,waterTable,selected.flow].filter(Boolean))
 }catch(e){postMessage({error:e.message})}
}
