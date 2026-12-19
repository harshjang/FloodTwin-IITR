// Closed-form checks run against the same kernels used by the browser.
const fs=require('node:fs'),assert=require('node:assert/strict')
const {inertial,wavePipe}=new Function('self',fs.readFileSync('src/rain-worker.js','utf8')+';return {inertial,wavePipe}')({})
const tests=[]
function test(name,value,target,tolerance,unit){
 const error=Math.abs(value-target)
 console.log(name,value,target,error)
 assert(error<=tolerance,name)
 tests.push({name,value,target,tolerance,unit})
}
test('Surface · still water',inertial(0,1,.023,.25,0,.2),0,1e-12,'m²/s')
let q=0
for(let j=0;j<5000;j++)q=inertial(q,1,.03,.1,.001,.1)
test('Surface · uniform Manning flow',q,.1**(5/3)*Math.sqrt(.001)/.03,1e-7,'m²/s')
// Linear long wave in a reflective 100 m basin after 1/4 period.
function seiche(){
 const h=new Float64Array(100),q=new Float64Array(101),a=.0001,H=.2
 for(let i=0;i<100;i++)h[i]=H+a*Math.cos(Math.PI*(i+.5)/100)
 let t=0,T=50/Math.sqrt(9.81*H)
 while(t<T){
  const dt=Math.min(.1,T-t)
  for(let i=1;i<100;i++)q[i]=inertial(q[i],1,0,Math.max(h[i-1],h[i]),h[i-1]-h[i],dt)
  for(let i=0;i<100;i++)h[i]+=dt*(q[i]-q[i+1])
  t+=dt
 }
 return Math.max(...h.map(x=>Math.abs(x-H)))/a
}
test('Surface · standing wave residual',seiche(),0,.01,'fraction')
const l=wavePipe(100,.5,0)
l.A.fill(l.area(.6))
for(let i=0;i<200;i++)l.step(.01,.6,1)
test('Pipe · static pressure',Math.max(...l.Q.map(Math.abs)),0,1e-10,'m³/s')
const b=wavePipe(100,.5,.002)
const A=b.area(.2),R=A/(b.F/.5+.4),expected=A*R**(2/3)*Math.sqrt(.002)/.013
b.A.fill(A);b.Q.fill(expected)
b.step(.01,.2,1)
test('Pipe · steady interior flow',b.Q[10],expected,1e-10,'m³/s')
function dam(dx){
 const b=wavePipe(100,.5,0,dx,0)
 b.A.fill(b.area(.2),0,b.A.length/2)
 const start=b.volume()
 let t=0,dv=0
 while(t<10){
  const dt=Math.min(b.limit(0),10-t)
  dv+=b.step(dt,0,0);t+=dt
 }
 assert(Math.abs(start-b.volume()-dv)<1e-8)
 // Ritter dry-bed dam break, averaged at origin (t=10 s, before reflections).
 return b.depth((b.A[b.A.length/2-1]+b.A[b.A.length/2])*.5)
}
const coarse=dam(5),fine=dam(.5),ref=4*.2/9
test('Pipe · dam break, 5 m cells',coarse,ref,.025,'m')
test('Pipe · dam break, 0.5 m cells',fine,ref,.006,'m')
assert(Math.abs(fine-ref)<Math.abs(coarse-ref))
const r=wavePipe(50,.15,0)
let incoming=0
for(let j=0;j<300;j++)incoming-=r.step(.01,.35,1)
assert(incoming>0&&r.read(3).ls<0)
test('Pipe · reverse flow balance',r.volume()-incoming,0,1e-9,'m³')
fs.writeFileSync('dist/bench.json',JSON.stringify(tests))
