'use strict';
const el=id=>document.getElementById(id), boxes=[...document.querySelectorAll('#checks input')];
const scenes=[
['When does flooding peak?','Imagine the rain has just stopped at IIT Roorkee. Is the worst over? In this simulation, water keeps spreading for another three minutes.',0,30],
['A storm in fifteen minutes','FloodTwin tests a steady downpour of sixty millimetres per hour for fifteen minutes. Follow the chart below. It counts land under at least five centimetres of water.',0,30],
['The delayed peak','Water still moves towards low ground after the rain ends. At minute eighteen, the flooded area reaches nine thousand three hundred and seventy-nine square metres. That’s the view on the left.',0,36],
['What if we store the runoff?','Try temporary storage alone. It holds some runoff back. Of the three individual measures tested here, storage gives the largest reduction in peak flooded area.',4,36],
['614 square metres less','Now add storm drains and paving that lets water soak through. On the right, the combined plan cuts the peak area by six and a half percent. Much of the flooding remains.',7,36],
['What should we check on site?','At minute twenty, over eight thousand square metres still meet the threshold. Compare the plans below, then check drain levels and recorded water depths on campus before choosing where to invest.',7,40]
];
const fmt=n=>n.toLocaleString('en-US');
function chart(){
 const mask=boxes.reduce((n,b)=>n+(b.checked?+b.value:0),0), a=areas[mask],i=+el('time').value;
 const path=v=>v.map((n,j)=>(j?'L':'M')+(60+16.8*j)+' '+(160-n*.0148)).join(' ');
 el('baseline').setAttribute('d',path(areas[0]));
 el('selected').setAttribute('d',path(a));
 el('cursor').setAttribute('d','M'+(60+16.8*i)+' 12v148');
 const peak=Math.max(...a),delta=Math.max(...areas[0])-peak;
 el('result').textContent='Peak '+fmt(peak)+' m² · '+(mask?fmt(delta)+' m² less ('+(100*delta/9379).toFixed(1)+'%)':'Without measures')+' · '+costs[mask]+' credits';
 el('reading').textContent='Minute '+i/2+' · Selected '+fmt(a[i])+' m² · Without measures '+fmt(areas[0][i])+' m²';
 el('time').setAttribute('aria-valuetext',i/2+' minutes');
}
function view(pair){
 el('campus').hidden=pair;el('pair').hidden=!pair;
 el('overview').setAttribute('aria-pressed',!pair);el('compare').setAttribute('aria-pressed',pair);
}
let picked=false,i=0,playing=false,done=false,token=0,timer,voices=[];
const synth=window.speechSynthesis;
function list(){
 const prev=el('voice').value;
 voices=(synth?.getVoices()||[]).filter(v=>v.localService&&/^en([-_]|$)/i.test(v.lang))
 .sort((a,b)=>score(b)-score(a));
 function score(v){return 5*Number(/neural|natural|premium|enhanced/i.test(v.name))+2*Number(v.lang==='en-IN')+Number(v.default)}
 el('voice').replaceChildren(...voices.map(v=>new Option(v.name,v.voiceURI)),new Option('Captions only','silent'));
 if([...el('voice').options].some(o=>o.value===prev)&&(picked||prev!=='silent'))el('voice').value=prev;
 if(!playing)el('status').textContent=voices.length?'Narration uses a voice on this device.':'No local English voice detected. Captions available.';
}
function stop(){
 token++;clearTimeout(timer);if(playing)synth?.cancel();playing=false;el('play').textContent=done?'Replay tour':'Play tour';
}
function show(){
 const [title,words,mask,t]=scenes[i];
 el('step').textContent='CAMPUS TOUR  /  '+(i+1)+' OF '+scenes.length;
 el('title').textContent=title;el('words').textContent=words;
 boxes.forEach(b=>b.checked=!!(mask&+b.value));el('time').value=t;chart();view(i>=2);
 el('prev').disabled=i===0;el('next').disabled=i===scenes.length-1;
}
function run(){
 stop();playing=true;el('play').textContent='Pause';const id=token;
 const words=scenes[i][1],rate=+el('speed').value;
 const advance=()=>{if(id!==token)return;if(i===scenes.length-1){done=true;stop();el('status').textContent='Tour complete. Try a different plan below.'}else{i++;show();run()}};
 const captions=()=>{if(id!==token)return;clearTimeout(timer);el('status').textContent='Playing captions';timer=setTimeout(advance,words.split(/\s+/).length*430/rate)};
 const voice=voices.find(v=>v.voiceURI===el('voice').value);
 if(!voice)return captions();
 const u=new SpeechSynthesisUtterance(words.replace('IIT','I I T'));u.voice=voice;u.lang=voice.lang;u.rate=rate;
 u.onend=()=>{if(id===token){clearTimeout(timer);timer=setTimeout(advance,550)}};u.onerror=captions;
 el('status').textContent='Playing · '+voice.name;
 timer=setTimeout(captions,30000/rate);synth.speak(u);
}
function manual(){done=false;stop();el('status').textContent='Play restarts this scene.'}
el('play').onclick=()=>{if(playing)return manual();if(done){i=0;done=false}show();run()};
for(const [name,d] of [['prev',-1],['next',1]])el(name).onclick=()=>{i+=d;done=false;show();if(playing)run();else stop()};
for(const name of ['speed','voice'])el(name).onchange=()=>{if(name==='voice')picked=true;if(playing)run()};
el('overview').onclick=()=>{manual();view(false)};el('compare').onclick=()=>{manual();view(true)};
for(const input of [...boxes,el('time')])input.oninput=()=>{manual();chart()};
window.addEventListener('pagehide',stop);
synth?.addEventListener('voiceschanged',list);list();show();
