(function(){
'use strict';
const D=window.Deck,C=D.C,ST=window.STUDY,$=D.$,$$=D.$$;
/* columns of s: t50,t100,t200,goodput,offered,loss,whole,rtt */
D.summary=(sc,ra,arm,po)=>{const R=Object.keys(ST.runs).filter(k=>k.startsWith(`${sc}|${ra}|${arm}|${po}|`)).map(k=>ST.runs[k].s);return[...Array(8)].map((_,i)=>D.mean(R.map(s=>s[i])))};
const DISP='Red Hat Display',MONO='Red Hat Mono';

/* title ------------------------------------------------------------ */
D.add(D.gl({id:'title',title:'Opening question',plain:true,steps:0,A:{t:15},B:{t:10},
 html:`<div class="abs view" id="hero" style="inset:0"></div><div class="abs" style="inset:0;background:linear-gradient(90deg,#0a0f1a 0,#0a0f1af0 30%,#0a0f1a00 58%);pointer-events:none"></div>
 <div class="abs" style="left:96px;top:104px;width:900px"><h1 style="font:700 82px/1.04 var(--disp);letter-spacing:-.024em">Timely UDP Delivery and Recovery in Simulated Two-Hop Wi-Fi 6 Networks</h1>
 <p style="font:500 40px/1.3 var(--disp);color:var(--ok);margin-top:44px;max-width:760px">When a wireless path slows down, should the sender find the cause before it slows down too?</p></div>
 <div class="abs" style="left:96px;bottom:84px"><p style="font:600 38px/1.3 var(--disp)">Omar Abdallah Mohammad Alsaeed</p><p class="lead" style="margin-top:6px;font-size:31px">Department of Computer Science, Wireless Networks<br>An-Najah National University<br>Course instructor: Dr. Jehad M. Hamamreh</p></div>`,
 enter(){const v=D.view;v.mount($('#hero',this.el),1920,1080,{shift:[-400,-20],controls:false,labels:false});v.traffic=true;v.other=false;v.ray=false;v.obs=false;v.mode='persp';v.load('G7')},
 skip(){D.view.skip()},restart(){D.view.load('G7')},
 frame(t,dt){const v=D.view;v.frame(dt);const o=(t%16)>8;if(v.obs!==o&&t>6)v.obstruct(o)}}));

/* five questions --------------------------------------------------- */
const ISO=(u,ox,oy)=>{const p=(x,y,z)=>[(ox+(x-y)*.866*u).toFixed(1),(oy+(x+y)*.5*u-z*u).toFixed(1)].join();
 const f=(q,c)=>`<polygon points="${q.map(a=>p(...a)).join(' ')}" fill="${c}"/>`;
 const sh=(c,k)=>{const n=parseInt(c.slice(1),16);return'#'+[16,8,0].map(s=>Math.round(Math.min(255,((n>>s)&255)*k)).toString(16).padStart(2,'0')).join('')};
 return{p,f,b:(x,y,z,w,d,h,c)=>f([[x,y+d,z],[x+w,y+d,z],[x+w,y+d,z+h],[x,y+d,z+h]],sh(c,.62))+f([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h]],sh(c,.82))+f([[x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]],sh(c,1.08)),
  n:(x,y,z,c)=>{const[a,b]=p(x,y,z).split(',');return`<circle cx="${a}" cy="${b}" r="8" fill="${c}"/><circle cx="${a}" cy="${b}" r="15" fill="none" stroke="${c}" stroke-width="3" opacity=".55"/>`},
  l:(a,b,c)=>{const[q,w]=p(...a).split(','),[e,r]=p(...b).split(',');return`<line x1="${q}" y1="${w}" x2="${e}" y2="${r}" stroke="${c}" stroke-width="4" stroke-dasharray="10 8" class="fl"/>`}}};
const path=(i,a,b,c)=>i.l(a,b,C.ok)+i.l(b,c,C.ok)+i.n(...a,C.ok)+i.n(...b,C.ink)+i.n(...c,C.track);
const TILE={
 'Factory monitoring':i=>i.b(0,0,0,6,4,.15,'#55647a')+i.b(.6,.6,.15,1.2,1,1.2,'#3f7f9f')+i.b(2.4,.6,.15,1.2,1,1.2,'#3f7f9f')+i.b(4.2,.6,.15,1.2,1,1.2,'#3f7f9f')+i.b(.6,2.5,.15,4.6,.5,.5,'#b98b5a')+path(i,[.4,3.8,1.6],[3,3.2,2.4],[5.7,.5,2.2]),
 'Surveillance':i=>i.b(0,0,0,6,4,.15,'#4a5a52')+i.b(3.2,.4,.15,2.2,1.7,1.5,'#b9a58c')+i.b(1,2.4,.15,.16,.16,2,'#9aa8b8')+i.b(3,3.3,.15,.16,.16,1.7,'#9aa8b8')+path(i,[1.08,2.48,2.3],[3.08,3.38,2.0],[4.3,1.2,1.9]),
 'Campus links':i=>i.b(0,0,0,6,4,.15,'#4d5f4f')+i.b(.3,.3,.15,1.5,1.2,1.7,'#c4a37c')+i.b(2.5,1.9,.15,1.3,1.3,1.1,'#aeb9c6')+i.b(4.5,.4,.15,1.2,1.5,2.1,'#c4a37c')+path(i,[1,.9,2.1],[3.1,2.5,1.5],[5.1,1.1,2.5]),
 'Smart buildings':i=>i.b(.8,.4,0,3.6,3,1,'#8fa3bb')+i.b(.8,.4,1.08,3.6,3,1,'#a6b7ca')+i.b(.8,.4,2.16,3.6,3,1,'#bccad9')+path(i,[1,3.6,.6],[4.6,2.2,1.6],[2.4,1.5,3.5]),
 'Remote telemetry':i=>i.b(0,0,0,6,4,.15,'#6a5f45')+i.b(.5,2.4,.15,.9,.9,.9,'#9aa8b8')+i.b(2.9,1.6,.15,.18,.18,2.5,'#c9d2dc')+i.b(4.6,.5,.15,1,1,1.1,'#b9a58c')+i.b(.6,.5,.15,1.6,.8,.12,'#2f5f8f')+path(i,[.95,2.85,1.3],[3,1.7,2.9],[5.1,1,1.6]),
 'No cable between rooms':i=>i.b(0,0,0,6,4,.15,'#8a6a4a')+i.b(0,0,.15,6,.1,1.2,'#d8cfc0')+i.b(2,0,.15,.1,2.4,1.2,'#d8cfc0')+i.b(4.1,0,.15,.1,2.4,1.2,'#d8cfc0')+path(i,[.9,1.6,.9],[3.1,2.9,1.1],[5.2,1.4,.9])};
const Q5=[['WHAT','What is the project?'],['WHY','Why do we need it?'],['WHO','Who can benefit from it?'],['WHERE','Where can it be used?'],['HOW','How does it work and how can it be used?']];
const ans=(h,t)=>`<p style="font:600 41px/1.22 var(--disp);color:var(--ink)">${h}</p>${t||''}`;
D.add({id:'five',thumb:4,title:'Five questions: what, why, who, where, how',steps:5,A:{t:80},B:{t:75},plain:false,
 html:`<div class="abs" id="q5l" style="left:96px;top:96px;width:600px"></div>${Q5.map((q,i)=>`<div class="abs q5p" data-s="${i+1}-${i+1}" style="left:700px;top:96px;width:1130px;height:870px"><p style="font:500 32px/1 var(--text);color:var(--ok);margin-bottom:20px">${q[1]}</p>${[
 ans('A simulation study of UDP video-like traffic over two Wi-Fi 6 hops, and of a sender that changes its own rate.','<div id="q5a" style="margin-top:26px"></div>'),
 ans('Data can arrive and still be useless. Counting only losses hides that.','<div id="q5b" style="margin-top:40px"></div>'),
 ans('People who build or run wireless links that carry time-critical data.','<div id="q5c" style="margin-top:30px"></div>'),
 ans('Wherever a cable to the next router is missing.','<div id="q5d" style="margin-top:14px"></div>'),
 ans('The sender repeats four actions every six seconds.','<div id="q5e" style="margin-top:22px"></div>')][i]}</div>`).join('')}`,
 init(el,s){
  $('#q5l',el).innerHTML=Q5.map((q,i)=>`<button class="q5w" data-i="${i+1}"><b>${q[0]}</b><span>${q[1]}</span></button>`).join('');
  $$('.q5w',el).forEach(b=>b.onclick=()=>D.setStep(+b.dataset.i));
  s.cv=D.canvas($('#q5a',el),1130,620);s.cw=D.canvas($('#q5b',el),1130,560);s.ch=D.canvas($('#q5e',el),1130,600);
  $('#q5c',el).innerHTML=`<div style="display:grid;grid-template-columns:440px 1fr;row-gap:0">${[['Wireless network engineers','judge a rate rule over the fault and the recovery'],['Network administrators','see that low loss can hide late data'],['Industrial monitoring operators','decide which streams may slow down'],['Surveillance designers','size a camera stream for the relay'],['IoT developers','plan for missing reports'],['Mesh network designers','test moved walls and busy relays'],['Researchers','replay the same runs with a new rule']].map(([a,b])=>`<div style="font:600 32px/1.2 var(--disp);padding:17px 0;border-top:1.5px solid var(--line)">${a}</div><div class="lead" style="font-size:30px;padding:17px 0;border-top:1.5px solid var(--line)">${b}</div>`).join('')}</div><p class="note" style="margin-top:22px">Potential beneficiaries. The study itself used synthetic UDP traffic.</p>`;
  $('#q5d',el).innerHTML=`<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px 20px">${Object.entries(TILE).map(([n,f])=>{const i=ISO(34,152,74);return`<div>${D.svg(360,250,f(i))}<p style="font:600 29px/1.1 var(--disp);margin-top:2px">${n}</p></div>`}).join('')}</div><p class="lead" style="margin-top:24px;font-size:31px;border-top:2px solid var(--line);padding-top:18px"><b>When:</b> a path gets blocked, other traffic appears, round trips climb, reports go missing, or the path has just recovered.</p><p class="note" style="margin-top:10px">Potential uses. None was tested individually.</p>`},
 step(n){this.n=n;this.time=0;$$('.q5w',this.el).forEach((b,i)=>{b.classList.toggle('on',i+1===n);b.classList.toggle('sm',n>0)});$('#q5l',this.el).classList.toggle('op',n>0);this.draw()},
 draw(){this.paint(D.reduced?9:this.time||0)},frame(t){this.paint(D.reduced?9:t)},
 paint(t){const ov=document.body.classList.contains('overview');if(this.n===1||ov)this.what(t);if(this.n===2||ov)this.why(ov?9:t);if(this.n===5||ov)this.how(t)},
 what(t){const{g}=this.cv;this.cv.clear();const X=[130,550,970],y=180;
  g.lineWidth=5;g.strokeStyle=C.line;g.beginPath();g.moveTo(X[0],y);g.lineTo(X[2],y);g.stroke();
  for(let i=0;i<9;i++){const u=((t*.16+i/9)%1),x=X[0]+60+(X[2]-X[0]-120)*u;if(Math.abs(x-X[1])<62)continue;g.fillStyle=C.ok;g.fillRect(x-15,y-9,30,18)}
  [['Sender','camera or sensor',C.ok],['Relay','repeats every packet',C.ink],['Destination','counts what is on time',C.track]].forEach(([a,b,c],i)=>{g.fillStyle=C.bg;g.strokeStyle=c;g.lineWidth=5;g.beginPath();g.arc(X[i],y,46,0,7);g.fill();g.stroke();D.text(g,'SRD'[i],X[i],y+3,{size:44,weight:700,color:C.ink,align:'center',base:'middle',font:DISP});D.text(g,a,X[i],y+92,{size:32,weight:700,color:C.ink,align:'center',font:DISP});D.text(g,b,X[i],y+128,{size:28,align:'center'})});
  D.text(g,'Wi-Fi hop 1',(X[0]+X[1])/2,y-34,{align:'center'});D.text(g,'Wi-Fi hop 2',(X[1]+X[2])/2,y-34,{align:'center'});
  /* knob at the sender */
  const r=[50,25,37.5,50][Math.floor(t/1.5)%4];D.text(g,'sending rate',X[0],36,{align:'center',size:28});D.text(g,r+' Mbit/s',X[0],76,{align:'center',size:36,weight:700,color:r<50?C.late:C.ok,font:MONO});
  const L=[['UDP','sends packets with no built-in rate control'],['Wireless backhaul','the Wi-Fi link that replaces the cable behind a router'],['Track','my rule: look at delay and reports, then set the next rate'],['Tools','started with iperf3, finished with ns-3 and Sionna RT']];
  L.forEach(([a,b],i)=>{const yy=398+i*66;D.text(g,a,0,yy,{size:34,weight:700,color:C.ink,font:DISP});D.text(g,b,316,yy,{size:31})})},
 why(t){const{g}=this.cw;this.cw.clear();const a=D.summary('G7','fixed','wall','fixed'),W=1110,off=a[4],k=D.ease(t/1.4),k2=D.ease((t-1.6)/1),w1=W*a[3]/off,w2=W*a[1]/off;
  D.text(g,'What a loss counter sees',0,34,{size:30,color:C.mut});g.fillStyle='#d8dde6';g.fillRect(0,54,w1*k,96);if(k>.9){D.text(g,a[3].toFixed(2)+' of '+off.toFixed(2)+' Mbit/s arrived',26,116,{size:40,weight:700,color:'#0a0f1a',font:DISP})}
  D.text(g,'What the application can use within 100 ms',0,226,{size:30,color:C.mut});g.fillStyle=C.ok;g.fillRect(0,246,w2*k2,96);g.fillStyle=C.late;g.fillRect(w2*k2+(k2>.02?4:0),246,Math.max(0,(w1-w2)*k2-4),96);
  if(k2>.9){D.text(g,a[1].toFixed(2)+' on time',26,308,{size:40,weight:700,color:'#0a0f1a',font:DISP});D.text(g,(a[3]-a[1]).toFixed(2)+' late',w2+26,308,{size:40,weight:700,color:'#0a0f1a',font:DISP})}
  D.text(g,'Apartment scene G7, steel door closed, constant rate, ten recorded runs.',0,404,{size:28});D.text(g,'Wi-Fi resent the frames until they arrived. The resending took the time.',0,446,{size:32,color:C.ink,weight:600})},
 how(t){const{g}=this.ch;this.ch.clear();const N=[['Send','UDP for 4 seconds'],['Measure','ten delay probes'],['Report','what reached D'],['Decide','the next rate']],k=Math.floor(t/1.1)%4;
  N.forEach(([a,b],i)=>{const x=i*288,on=i===k||D.reduced;g.fillStyle=on?C.track:C.panel;g.fillRect(x,0,262,150);D.text(g,a,x+24,62,{size:42,weight:700,color:on?'#04121a':C.ink,font:DISP});D.text(g,b,x+24,110,{size:27,color:on?'#04121a':C.mut});if(i<3){g.fillStyle=C.dim;g.beginPath();g.moveTo(x+267,66);g.lineTo(x+283,75);g.lineTo(x+267,84);g.fill()}});
  D.text(g,'How the study was built',0,228,{size:34,weight:700,color:C.ink,font:DISP});
  ['Draw a room, place five radios.','Sionna RT computes the signal loss between them.','ns-3 sends every packet with those losses and records each decision.','The same run is repeated with five rules and compared.'].forEach((s,i)=>{g.fillStyle=C.ok;g.font=`600 30px '${MONO}'`;g.textAlign='left';g.fillText(i+1,0,278+i*46);D.text(g,s,40,278+i*46,{size:31})});
  g.fillStyle='#05080e';g.fillRect(0,462,1130,104);g.strokeStyle=C.line;g.lineWidth=2;g.strokeRect(1,463,1128,102);D.text(g,'python3 -B score.py ../evaluation',28,506,{size:31,color:C.ok,font:MONO});D.text(g,'Recomputes the tables from the archived counters, without a new simulation.',28,546,{size:27})}});
D.setStep=n=>{const s=D.cur;D.step=n;D.go(s,n)};

/* who: factory ----------------------------------------------------- */
const WHO=[
 ['Monitoring operator','Alarms and images reach the control room after the moment has passed.','Shows that a healthy loss counter can hide late data.','Which streams slow down first when a link degrades.','Tested with synthetic UDP, not with cameras or machines.'],
 ['Network engineer','A rate rule looks good in a short fault test.','Measures the fault and the recovery in the same unit.','Judge a rule over the whole period before choosing it.','No rule was best in every scene.'],
 ['Administrator','Users complain while the dashboard shows no loss.','Separates arrived data from data that arrived in time.','Add a deadline metric next to loss.','No production network was measured.'],
 ['Surveillance designer','One wireless relay carries several cameras.','Shows how relay load alone delays a stream.','How much traffic one relay should carry.','No codec or picture quality was tested.'],
 ['IoT developer','Reports from the receiver sometimes vanish.','Prices the cautious reaction: 6 to 18% less on time.','What a device does when feedback is missing.','One packet size and one sending pattern.'],
 ['Mesh designer','A moved shelf or a closed door changes a link.','Five room models with known losses, open and blocked.','Where to place the relay, and what to test.','Five designed rooms, not a sample of buildings.'],
 ['Researcher','Rules are compared under different random events.','Same identifier, same event, five rules, all records kept.','Replay the archive with a new rule.','No comparison with GCC, SCReAM or BBR.']];
D.add(D.gl({id:'who',title:'Who benefits: a factory example',steps:1,A:{t:30},
 html:`<h1>Who benefits? Start with a factory.</h1><div class="abs view" id="fac" style="left:0;top:150px;width:1180px;height:680px"></div>
 <div class="abs" style="left:96px;top:820px;width:1060px"><p data-s="0-0" class="lead" style="font-size:33px"><b>Normal.</b> The camera reaches the control room through a wireless relay.</p><p data-s="1" class="lead" style="font-size:33px;margin-top:-48px"><b style="color:var(--late)">Blocked.</b> Pallets stand in the path. Wi-Fi resends, so images arrive, but after the operator needed them.</p></div>
 <div class="abs" style="left:1200px;top:160px;width:624px"><div id="whb" class="whb" style="display:flex;flex-wrap:wrap;gap:8px"></div><div id="wht" style="margin-top:18px"></div></div>`,
 src:[['concept','Example of use. This factory was not simulated, and the uses listed are potential.']],
 init(el,s){s.set=D.seg($('#whb',el),'',WHO.map((w,i)=>[i,w[0]]),0,i=>s.info(+i));s.info=i=>{const w=WHO[i];$('#wht',el).innerHTML=[['Their problem',w[1]],['How this helps',w[2]],['A decision they can make',w[3]],['Why not deploy it yet',w[4],1]].map(([a,b,n])=>`<div style="border-top:1.5px solid var(--line);padding:11px 0 13px"><p style="font:600 27px/1.2 var(--text);color:${n?C.late:C.ok}">${a}</p><p style="font:500 32px/1.22 var(--disp);margin-top:4px">${b}</p></div>`).join('')};s.info(0)},
 enter(){const v=D.view;v.mount($('#fac',this.el),1180,680,{});v.obs=D.step>0;v.traffic=true;v.other=false;v.ray=false;v.mode='persp';v.load(D.FACTORY)},
 step(n){if(D.view.host)D.view.obstruct(n>0)},skip(){D.view.skip()},restart(){D.view.obstruct(false,true);D.view.obstruct(D.step>0)},reset(){this.set(0)},
 frame(t,dt){D.view.frame(dt)}}));

/* origin ----------------------------------------------------------- */
D.add({id:'origin',title:'From the original tool to my contribution',steps:3,A:{t:40},B:{t:30},
 html:`<h1>From the Original Tool to My Contribution</h1><div class="abs" id="org" style="left:96px;top:160px"></div>
 <div class="abs" data-s="3" style="left:96px;top:884px;width:1728px;border-top:2px solid var(--track,#19b0d0);padding-top:20px"><p style="font:600 37px/1.25 var(--disp)">What the runs showed: <span style="color:${C.late}">a correct cause can still lead to a worse action</span>, and <span style="color:${C.late}">a gain during a fault can vanish during recovery</span>.</p></div>`,
 init(el,s){s.cv=D.canvas($('#org',el),1728,710)},step(n){this.n=n;this.time=0},draw(){this.paint(9)},frame(t){this.paint(D.reduced?9:t)},
 paint(t){const{g}=this.cv;this.cv.clear();const ov=document.body.classList.contains('overview'),n=ov?3:this.n||0;
  const old=(x,y,w,h,a,b)=>{g.strokeStyle=C.dim;g.lineWidth=3;g.strokeRect(x,y,w,h);D.text(g,a,x+w/2,y+(b?h/2-4:h/2+11),{size:31,weight:600,color:C.ink,align:'center',font:DISP});if(b)D.text(g,b,x+w/2,y+h/2+30,{size:26,align:'center'})};
  const mine=(x,y,w,h,a,b)=>{g.fillStyle=C.track;g.fillRect(x,y,w,h);D.text(g,a,x+w/2,y+(b?h/2-4:h/2+11),{size:31,weight:700,color:'#04121a',align:'center',font:DISP});if(b)D.text(g,b,x+w/2,y+h/2+30,{size:26,color:'#04121a',align:'center'})};
  const ar=(x1,y1,x2,y2,c,lab,lx,ly)=>{g.strokeStyle=c;g.lineWidth=4;g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();const a=Math.atan2(y2-y1,x2-x1);g.fillStyle=c;g.beginPath();g.moveTo(x2,y2);g.lineTo(x2-18*Math.cos(a-.42),y2-18*Math.sin(a-.42));g.lineTo(x2-18*Math.cos(a+.42),y2-18*Math.sin(a+.42));g.fill();if(lab)D.text(g,lab,lx,ly,{size:26,align:'center'})};
  const run=(x1,x2,y,k,c)=>{for(let i=0;i<k;i++){const u=(t*.45+i/k)%1;g.fillStyle=c;g.fillRect(x1+(x2-x1)*u-9,y-7,18,14)}};
  /* legend */
  g.strokeStyle=C.dim;g.lineWidth=3;g.strokeRect(1,4,30,24);D.text(g,'already existed',44,26,{size:28});g.fillStyle=C.track;g.fillRect(272,3,32,26);D.text(g,'built in my project',318,26,{size:28});
  const K=[0,608,1216],w=512,tw=i=>i===n&&!ov?D.ease(t/.7):n>=i?1:0;
  const head=(x,a,b)=>{D.text(g,a,x,92,{size:38,weight:700,color:C.ink,font:DISP});D.text(g,b,x,128,{size:27})};
  const foot=(x,y,L)=>L.forEach(([a,b],i)=>{D.text(g,a,x,y+i*76,{size:27,weight:600,color:i===L.length-1&&L.length>1?C.late:C.ok});D.text(g,b,x,y+34+i*76,{size:28,color:C.ink})});
  {const x=K[0];g.globalAlpha=tw(0);head(x,'iperf3','open source, by ESnet');old(x,286,190,104,'client','sender');old(x+322,286,190,104,'server','receiver');ar(x+196,318,x+316,318,C.ok,'UDP',x+256,296);run(x+206,x+300,318,3,C.ok);ar(x+316,362,x+196,362,C.mut,'report',x+256,396);
   foot(x,496,[['Why I chose it','open, sets a UDP rate, reports arrivals'],['It already could','send at one requested rate'],['Missing','nobody chooses the next rate']]);g.globalAlpha=1}
  {const x=K[1],k=tw(1);if(k>0){g.globalAlpha=k;head(x,'External controller','Python around unmodified iperf3');mine(x+110,164,292,82,'my rate rule');old(x,286,190,104,'client','unchanged');old(x+322,286,190,104,'server','unchanged');ar(x+196,318,x+316,318,C.ok);run(x+206,x+300,318,3,C.ok);ar(x+400,284,x+352,250,C.mut);ar(x+160,250,x+112,284,C.track);D.text(g,'report',x+424,266,{size:26});D.text(g,'next -b',x+4,266,{size:26,color:C.track});
   foot(x,496,[['I added','check the report, cut or raise the rate'],['It could','react between two bursts'],['Missing','a home path hides why it slowed']]);g.globalAlpha=1}}
  {const x=K[2],k=tw(2);if(k>0){g.globalAlpha=k;head(x,'Simulation study','every cause known, every run repeatable');old(x,164,248,66,'Sionna RT');old(x+264,164,248,66,'ns-3');mine(x,244,248,66,'5 room models');mine(x+264,244,248,66,'relay and traffic');mine(x,324,248,66,'5 rate rules');mine(x+264,324,248,66,'paired analysis');
   foot(x,496,[['I added','Track, four rivals, scenes, checks'],['It can','replay one fault with five rules'],['Still missing','a test on real hardware']]);g.globalAlpha=1}}
  for(const i of[1,2])if(n>=i){const x=K[i]-62;g.globalAlpha=tw(i);ar(x-8,338,x+32,338,C.ink);g.globalAlpha=1}}});

/* deadline --------------------------------------------------------- */
const DL={healthy:['Clear path',['G7','fixed','healthy','fixed']],wall:['Door closed',['G7','fixed','wall','fixed']],relay:['Busy relay',['G7','fixed','relay','fixed']]};
D.add({id:'deadline',title:'Arriving is not enough',steps:1,A:{t:25},B:{t:20},
 html:`<h1 id="dlh"></h1><div class="abs seg" id="dlc" style="left:96px;top:216px"></div><div class="abs" id="dl" style="left:96px;top:300px"></div>
 <div class="abs" data-s="1" style="left:1330px;top:300px;width:494px"><table style="width:100%;font-size:32px"><tbody id="dlt"></tbody></table><p class="lead" style="margin-top:26px;font-size:31px">Wi-Fi saves the packet by sending it again. That costs time.</p></div>`,
 src:[['recorded','Scene G7, fixed MCS 5, constant 50 Mbit/s bursts, 36 s event, ten runs. Position inside each delay band is illustrative.']],
 init(el,s){s.cv=D.canvas($('#dl',el),1170,650);s.mode='wall';s.set=D.seg($('#dlc',el),'',Object.entries(DL).map(([k,v])=>[k,v[0]]),'wall',m=>{s.mode=m;s.time=0;s.load()});
  s.load=()=>{const m=D.summary(...DL[s.mode][1]),[t50,t100,t200,gp,off,loss,,rtt]=m,N=200,c=[t50,t100-t50,t200-t100,gp-t200].map(v=>Math.round(v/off*N));c.push(Math.max(0,N-c.reduce((a,b)=>a+b,0)));
   const r=D.rng(5),B=[[6,50],[50,99],[101,200],[200,290]];let a=[];c.forEach((n,b)=>{for(let i=0;i<n;i++)a.push({b,d:b<4?B[b][0]+(B[b][1]-B[b][0])*Math.pow(r(),b===3?.8:1):150+r()*80})});
   for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}
   const col={};a.forEach((p,i)=>{p.t0=i*.018;if(p.b<4){const k=Math.floor(p.d/11);p.x=k*11+5.5;p.n=col[k]=(col[k]||0)+1}p.y=r()});s.p=a;
   $('#dlt',el).innerHTML=[['Offered',off.toFixed(2),C.mut],['Arrived',gp.toFixed(2),C.ink],['Within 100 ms',t100.toFixed(2),C.ok],['Late',(gp-t100).toFixed(2),C.late]].map(([a,b,c])=>`<tr><td>${a}</td><td class="mono" style="color:${c};font-size:42px;font-weight:600">${b}</td></tr>`).join('')+`<tr><td>Lost</td><td class="mono">${loss<.1&&loss>0?loss.toFixed(2):loss.toFixed(1)}%</td></tr><tr><td colspan="2" class="small" style="border:0">Mbit/s, averaged over the 6 s cycle</td></tr>`;
   $('#dlh',el).textContent=s.mode==='wall'?'Nearly every packet arrived. More than a quarter came too late.':s.mode==='healthy'?'On a clear path, every packet arrives in time.':'With a busy relay, almost nothing arrives in time.'};s.load()},
 restart(){this.time=0},reset(){this.set('wall')},draw(){this.paint(99)},frame(t){this.paint(D.reduced?99:t)},
 paint(t){const{g,w,h}=this.cv;this.cv.clear();const x0=30,X=d=>x0+d*(w-x0-40)/300,base=h-74;
  g.fillStyle='#0f2430';g.fillRect(X(0),0,X(100)-X(0),base);g.strokeStyle=C.dim;g.lineWidth=2;g.beginPath();g.moveTo(X(0),base);g.lineTo(X(300),base);g.stroke();
  for(const d of[0,50,100,200,300])D.text(g,d===300?'300 ms':String(d),X(d),base+38,{align:d===300?'right':'center',size:30});D.text(g,'one-way delay',X(150),base+66,{align:'center',size:28});
  g.strokeStyle=C.ink;g.lineWidth=6;g.beginPath();g.moveTo(X(100),0);g.lineTo(X(100),base);g.stroke();
  D.text(g,'on time',X(100)-22,44,{align:'right',color:C.ok,size:38,weight:700,font:DISP});D.text(g,'too late',X(100)+22,44,{color:C.late,size:38,weight:700,font:DISP});
  for(const p of this.p){const a=t-p.t0;if(a<0)continue;const dn=a*150,y0=90+p.y*(base-200);
   if(p.b===4){const d=Math.min(dn,p.d),f=Math.max(0,a-p.d/150);if(f>1)continue;g.globalAlpha=1-f;g.strokeStyle=C.lost;g.lineWidth=4;const x=X(d),y=y0+f*60;g.beginPath();g.moveTo(x-8,y-8);g.lineTo(x+8,y+8);g.moveTo(x+8,y-8);g.lineTo(x-8,y+8);g.stroke();g.globalAlpha=1;continue}
   const land=p.d/150,k=D.ease((a-land)/.3),d=Math.min(dn,p.d),x=X(d)+(X(p.x)-X(d))*k,yy=base-10-(p.n-1)*13.8,y=y0+(yy-y0)*k;g.fillStyle=d>100?C.late:C.ok;g.fillRect(x-15,y-5.5,30,11.5)}
  const lost=this.p.filter(p=>p.b===4).length;if(lost&&t>4)D.text(g,`${lost} of 200 lost`,X(298),44,{align:'right',color:C.lost,size:30});
  D.text(g,'one bar is 1/200 of the data sent',X(298),88,{align:'right',size:27})}});

/* network ---------------------------------------------------------- */
const NT=[['healthy','Healthy','Two hops share one channel. Each packet needs the air twice.','healthy'],['wall','Blocked link','Frames on hop 2 fail. Retries use the air and a queue grows at R.','wall'],['external','Other sender','Frames succeed, but R must wait while X transmits.','external'],['relay','Busy relay','A second flow enters at R and shares its queue.','relay'],['missing','Reports lost','Data still flows. The sender has lost its view.','missing']];
D.add({id:'network',title:'Two hops, different causes, one symptom',steps:3,A:{t:30},B:{t:20,steps:3},
 html:`<h1 id="nth">Two hops, one channel, one decision every six seconds</h1><div class="abs" id="ntc" style="left:96px;top:162px"></div><div class="abs" id="ntn" style="left:60px;top:250px"></div>
 <div class="abs" id="ntr" style="left:1330px;top:270px;width:494px"><p id="ntt" style="font:700 46px/1.15 var(--disp)"></p><p class="lead" id="ntd" style="margin-top:14px;min-height:150px"></p><p class="note" style="margin-top:20px">On time, out of 33.33 Mbit/s (G7, constant rate)</p><p class="big" id="ntv" style="font-size:124px;margin-top:6px"></p></div>
 <div class="abs" data-s="3" id="nts" style="left:0;top:150px;width:1920px;height:810px;background:var(--bg)"><div class="abs" id="ntg" style="left:96px;top:10px"></div><p class="abs" style="left:96px;top:706px;width:1728px;font:700 44px/1.2 var(--disp)">Usual advice: slow down for traffic, hold the rate for a weak link. Is that right here?</p></div>`,
 src:[['concept','Packet motion shows the mechanism, not to scale.'],['recorded','Large number and round-trip curves.']],
 init(el,s){s.cv=D.canvas($('#ntn',el),1240,700);s.net=new D.Net(s.cv,{w:1230,h:640});s.set=D.seg($('#ntc',el),'',NT.map(n=>[n[0],n[1]]),'healthy',m=>{s.net.set(m);s.info(m)});
  s.info=m=>{const n=NT.find(q=>q[0]===m);$('#ntt',el).textContent=n[1];$('#ntd',el).textContent=n[2];const a=m==='missing'?D.mean([1,2,3,4,5].map(i=>ST.runs[`G7|fixed|missing|fixed|6210${i}`].s[1])):D.summary('G7','fixed',m,'fixed')[1];$('#ntv',el).textContent=a.toFixed(1);$('#ntv',el).style.color=a>33?C.ok:C.late};s.info('healthy');
  const W=1728,H=650,x0=90,y0=60,w=W-x0-420,h=H-y0-90,X=t=>x0+t/96*w,Y=v=>y0+h-v/350*h,r=a=>ST.runs[`G10|fixed|${a}|fixed|62001`],on=r('wall').o/1000;
  let b=`<rect x="${X(on)}" y="${y0}" width="${X(on+36)-X(on)}" height="${h}" fill="#18233a"/><text x="${X(on+18)}" y="${y0-16}" text-anchor="middle">36 s fault</text>`;
  for(const v of[0,100,200,300])b+=`<line class="grid" x1="${x0}" x2="${x0+w}" y1="${Y(v)}" y2="${Y(v)}"/><text class="num" x="${x0-14}" y="${Y(v)+9}" text-anchor="end">${v}</text>`;
  for(const t of[0,24,48,72,96])b+=`<text class="num" x="${X(t)}" y="${y0+h+38}" text-anchor="middle">${t}</text>`;b+=`<text x="${x0+w/2}" y="${H-12}" text-anchor="middle">time, s</text><text class="ink b" x="0" y="24">Round trip seen by the sender, ms</text>`;
  for(const[a,n,c,yy]of[['wall','shutter closed',C.late,170],['relay','busy relay',C.load,240]]){const q=r(a).rtt;b+=`<polyline class="ntl" fill="none" stroke="${c}" stroke-width="7" stroke-linejoin="round" points="${q.map((v,i)=>X(i*6+3).toFixed(1)+','+Y(Math.min(v,350)).toFixed(1)).join(' ')}"/><rect x="${x0+w+44}" y="${yy-10}" width="40" height="9" fill="${c}"/><text class="ink" style="font-size:33px" x="${x0+w+98}" y="${yy+6}">${n}</text>`}
  b+=`<text x="${x0+w+44}" y="330" style="font-size:30px">Two causes.</text><text x="${x0+w+44}" y="370" style="font-size:30px">Nearly one picture.</text>`;
  $('#ntg',el).innerHTML=D.svg(W,H,b)},
 step(n){if(n<3)this.set(['healthy','wall','external'][n]);$('#nth',this.el).textContent=n>=3?'From the sender, the causes look alike':'Two hops, one channel, one decision every six seconds'},
 skip(){for(let i=0;i<60;i++)this.net.tick(.05);this.paint()},reset(){this.set('healthy')},restart(){this.net.reset()},
 frame(t,dt){if(D.step>=3&&t>1)return;if(!D.reduced||this.net.t<14)this.net.tick(D.reduced?.5:dt);this.paint()},draw(){this.paint()},
 paint(){const{g}=this.cv;this.cv.clear();this.net.draw();}});

/* gap -------------------------------------------------------------- */
D.add({id:'gap',title:'Research gap: three separate questions',steps:3,A:{t:30},
 html:`<h1>Three questions that are usually mixed into one</h1>
 <div class="abs" style="left:96px;top:180px;width:1728px">${[
 ['Diagnosis','Can the sender name the cause?','Studied before: Cen 2003, Rayanchu 2008, Leith 2010','In one known setup, 60 of 60. In a new room the same thresholds failed, so a label alone is fragile.','V9, V9.1, G3'],
 ['Action','Does the name improve the decision?','Closest work: Kriara 2012, for Wi-Fi link adaptation','Perfect labels still chose the weaker action. So we studied how deep to cut, and dropped the label.','V10, V11'],
 ['Recovery','Is the gain still there afterwards?','Real-time rate control exists: SCReAM, GCC, Sprout','Repeated control won during the fault and paid for it later. So we tested five new rooms.','V12, V13']].map(([a,b,c,d,e],i)=>`<div data-s="${i}" style="display:grid;grid-template-columns:330px 640px 1fr;gap:40px;padding:26px 0 28px;border-top:2px solid var(--line);align-items:start"><p style="font:700 60px/1 var(--disp);color:${C.track}">${a}</p><div><p style="font:600 37px/1.2 var(--disp)">${b}</p><p class="note" style="margin-top:8px">${c}</p></div><div><p style="font-size:31px;line-height:1.35;color:var(--ink)">${d}</p><p class="mono" style="font-size:26px;color:var(--mut);margin-top:8px">${e}</p></div></div>`).join('')}</div>
 <p class="abs lead" data-s="3" style="left:96px;top:822px;width:1728px;border-top:2px solid ${C.track};padding-top:24px;font-size:35px"><b>My contribution:</b> measure all three together, under known causes, in on-time data. It is evidence and a way to test, not a new protocol, and I do not claim to be the first.</p>`});
})();
