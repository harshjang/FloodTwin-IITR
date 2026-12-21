import * as T from 'three'
export function makeSurface(terrain,light){
 const roofMap=new T.DataTexture(light.roofs,500,222,T.RedFormat,T.FloatType)
 const shadows=new T.DataTexture(light.shade,500,222,T.RedFormat)
 roofMap.needsUpdate=shadows.needsUpdate=true
 const data=new Float32Array(500*222*4)
 const field=new T.DataTexture(data,500,222,T.RGBAFormat,T.FloatType)
 field.needsUpdate=true
 const uniforms={strength:{value:.9},spill:{value:new T.Vector3()},roofMap:{value:roofMap},shadows:{value:shadows},structures:{value:1},field:{value:field},clock:{value:0},rain:{value:0},alpha:{value:0}}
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
 uniform float clock,rain,structures,strength;
 uniform vec3 spill;
 uniform sampler2D roofMap,shadows;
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
   // Interference rings from a staggered second set of raindrop impacts.
   vec2 tile2=p*2.17+vec2(.37,.63);
   float seed2=hash(floor(tile2));
   vec2 off2=fract(tile2)-vec2(.31+.38*seed2,.31+.38*fract(seed2*21.));
   float age2=fract(clock*2.1+seed2*23.);
   float r2=length(off2);
   float d2=r2-age2*.29;
   wave+=off2/(.01+r2)*sin(d2*137.)*exp(-abs(d2)*38.)*(1.-age2)*rain*2.1;
   vec2 edge=vec2(depthAt(p+vec2(1.,0.))-depthAt(p-vec2(1.,0.)),depthAt(p+vec2(0.,1.))-depthAt(p-vec2(0.,1.)));
   wave+=clamp(edge*22.,vec2(-.7),vec2(.7))*(1.-smoothstep(.002,.04,h));
   // Expanding disturbance and aerated centre tied to the simulated spill rate.
   vec2 radial=p-spill.xy;
   float rangeM=length(radial);
   float strength=smoothstep(0.,16.,spill.z)*exp(-1.15*rangeM)*smoothstep(.001,.02,h);
   float phase=rangeM*16.-clock*7.+sin(p.x*5.+p.y*3.+clock);
   wave+=radial/max(.01,rangeM)*strength*4.5*sin(phase);
   float aeration=strength*(.45+.25*sin(phase)+.3*hash(floor((p-dir*clock*.3)*18.)));
   vec3 N=normalize(vec3(wave.x*.045*detail,1.,wave.y*.045*detail));
   vec3 sky=mix(vec3(.20,.43,.51),vec3(.81,.94,1.),pow(1.-abs(dot(N,eye)),2.));
   float fresnel=.10+.86*pow(1.-max(dot(eye,N),0.),3.);
   vec3 water=mix(vec3(.045,.42,.49),vec3(.004,.067,.155),1.-exp(-h*13.));
   vec3 ray=reflect(-eye,N);
   float shade=texture2D(shadows,p/vec2(500.,222.)).r*structures;
   float sun=pow(max(dot(ray,normalize(vec3(-220.,420.,130.))),0.),200.);
   // Approximate a reflected facade using the campus roof height raster.
   if(structures>.5 && ray.y>0. && dist<300.){
    for(int i=1;i<=18;i++){
     float stepM=float(i)*1.25;
     vec3 hit=wp+ray*stepM;
     if(hit.x<0.||hit.x>=500.||hit.z<0.||hit.z>=222.)break;
     float roof=texture2D(roofMap,hit.xz/vec2(500.,222.)).r;
     if(roof>0. && roof>hit.y){
      sky=mix(sky,vec3(.36,.34,.29)*(.55+.45*hit.y/roof),detail);
      sun*=1.-detail;
      break;
     }
    }
   }
   sun*=(1.-shade)*(1.-rain*.8);
   sky=mix(sky,vec3(.52,.61,.65),rain*.32);
   float shore=1.-smoothstep(.001,.012,h);
   water=mix(water,vec3(.22,.39,.35),shore*.45);
   vec3 col=mix(water*(1.-shade*.42),sky,fresnel)+vec3(.65,.75,.74)*sun+max(0.,ripple)*.24*detail;
   col=mix(col,vec3(.76,.91,.90),aeration*detail);
   float opacity=.09+.78*(1.-exp(-h*34.))+.1*fresnel;
   gl_FragColor=vec4(col,opacity*strength);
   #include <colorspace_fragment>
 }`})
 const surface=new T.Mesh(terrain.geometry,material)
 surface.name='Water surface';surface.renderOrder=2;surface.raycast=()=>{}
 terrain.add(surface)
 return {surface,opacity(x){uniforms.strength.value=x},structures(on){uniforms.structures.value=on?1:0},frame(now,next,rain,flow,event){
   uniforms.spill.value.set(event?.x||0,event?.z||0,event?.rate||0)
   for(let i=0;i<now.length;i++){data[4*i]=now[i]*.0001;data[4*i+1]=next[i]*.0001;data[4*i+2]=flow?.[2*i]||0;data[4*i+3]=flow?.[2*i+1]||0}
   field.needsUpdate=true;uniforms.alpha.value=0;uniforms.rain.value=rain
 },tick(t,f){uniforms.clock.value=t*.001;uniforms.alpha.value=f}}
}
