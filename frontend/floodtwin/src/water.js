import * as T from 'three'
export function makeSurface(terrain){
 const data=new Float32Array(500*222*4)
 const field=new T.DataTexture(data,500,222,T.RGBAFormat,T.FloatType)
 field.needsUpdate=true
 const uniforms={field:{value:field},clock:{value:0},rain:{value:0},alpha:{value:0}}
 const common=`
 uniform sampler2D field;
 uniform float alpha;
 varying vec3 wp;
 float depthAt(vec2 xz){
   vec2 pair=texture2D(field,xz/vec2(500.,222.)).rg;
   return mix(pair.r,pair.g,alpha);
 }`
 const material=new T.ShaderMaterial({uniforms,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2,
 vertexShader:common+`
 void main(){
   vec2 p=position.xz-.5;
   vec2 cell=floor(p)+.5,f=fract(p);
   float h=mix(mix(depthAt(cell),depthAt(cell+vec2(1,0)),f.x),
               mix(depthAt(cell+vec2(0,1)),depthAt(cell+vec2(1,1)),f.x),f.y);
   wp=position+vec3(0.,h,0.);
   gl_Position=projectionMatrix*modelViewMatrix*vec4(wp,1.);
 }`,
 fragmentShader:common+`
 uniform float clock,rain;
 float hash(vec2 p){return fract(sin(dot(p,vec2(63.7,129.5)))*43758.5453);}
 void main(){
   float h=depthAt(wp.xz); if(h<.001)discard;
   vec3 eye=normalize(cameraPosition-wp);
   vec2 p=wp.xz;
   float dist=length(cameraPosition-wp);
   float detail=1.-smoothstep(45.,280.,dist);
   vec2 velocity=texture2D(field,p/vec2(500.,222.)).ba;
   float speed=length(velocity);
   vec2 dir=velocity/max(.001,speed);
   float drift=dot(p,dir)*8.-clock*min(4.,speed*6.);
   vec2 wave=vec2(sin(p.x*3.1+p.y*1.4+clock*1.9)+sin(p.y*6.1-clock*2.4),cos(p.x*1.3-p.y*4.8+clock*1.55)+sin(p.x*7.2+clock*2.3));
   wave+=dir*sin(drift)*smoothstep(.01,.45,speed);
   wave*=smoothstep(.001,.018,h)*(.15+.65*rain+.5*min(1.,speed));
   vec2 tile=p*1.4;
   float seed=hash(floor(tile));
   vec2 offset=fract(tile)-vec2(.25+.5*seed,.25+.5*fract(seed*17.));
   float age=fract(clock*1.65+seed*15.);
   float radius=length(offset);
   float ripple=sin((radius-age*.27)*120.)*exp(-abs(radius-age*.27)*35.)*(1.-age)*rain;
   wave+=offset/(.01+radius)*ripple*3.;
   vec3 N=normalize(vec3(wave.x*.045*detail,1.,wave.y*.045*detail));
   vec3 sky=mix(vec3(.20,.43,.51),vec3(.81,.94,1.),pow(1.-abs(dot(N,eye)),2.));
   float fresnel=.10+.86*pow(1.-max(dot(eye,N),0.),3.);
   vec3 water=mix(vec3(.045,.42,.49),vec3(.004,.067,.155),1.-exp(-h*13.));
   float sun=pow(max(dot(reflect(-eye,N),normalize(vec3(-.31,.68,-.66))),0.),160.);
   float shore=1.-smoothstep(.001,.012,h);
   water=mix(water,vec3(.22,.39,.35),shore*.45);
   vec3 col=mix(water,sky,fresnel)+vec3(.65,.75,.74)*sun+max(0.,ripple)*.24*detail;
   float opacity=.09+.78*(1.-exp(-h*34.))+.1*fresnel;
   gl_FragColor=vec4(col,opacity);
   #include <colorspace_fragment>
 }`})
 const surface=new T.Mesh(terrain.geometry,material)
 surface.name='Water surface';surface.renderOrder=2;surface.raycast=()=>{}
 terrain.add(surface)
 return {surface,frame(now,next,rain,flow){
   for(let i=0;i<now.length;i++){data[4*i]=now[i]*.0001;data[4*i+1]=next[i]*.0001;data[4*i+2]=flow?.[2*i]||0;data[4*i+3]=flow?.[2*i+1]||0}
   field.needsUpdate=true;uniforms.alpha.value=0;uniforms.rain.value=rain
 },tick(t,f){uniforms.clock.value=t*.001;uniforms.alpha.value=f}}
}
