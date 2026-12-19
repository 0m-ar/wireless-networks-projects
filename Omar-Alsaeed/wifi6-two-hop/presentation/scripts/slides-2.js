(function(){
'use strict';
const D=window.Deck,C=D.C,ST=window.STUDY,SC=window.SCENES,$=D.$,$$=D.$$,DISP='Red Hat Display',MONO='Red Hat Mono';
const ov=()=>document.body.classList.contains('overview');
const G=['G7','G8','G9','G10','G11'],ORD=['fixed','d100','track','hard','simple'];

/* method ----------------------------------------------------------- */
const pipe=(cv,t)=>{const{g}=cv;cv.clear();const X=[150,505,864,1222,1578],Y=236,S=SC.G7;
  const band=(a,b,c,n,sub)=>{g.strokeStyle=c;g.lineWidth=6;g.beginPath();g.moveTo(a,10);g.lineTo(b,10);g.stroke();D.text(g,n,a,58,{size:36,weight:700,color:C.ink,font:DISP});D.text(g,sub,a,96,{size:28})};
  band(0,690,C.load,'Sionna RT, on the GPU','once per room, before any trial');band(738,1728,C.ok,'ns-3, on the CPU','every run: 2,985 simulations in the final study');
  g.strokeStyle=C.line;g.lineWidth=4;for(let i=0;i<4;i++){g.beginPath();g.moveTo(X[i]+140,Y+70);g.lineTo(X[i+1]-140,Y+70);g.stroke()}
  const u=(t*.42)%5,i=Math.floor(u),k=D.ease((u-i-.45)/.55);if(i<4&&k>0&&k<1){g.fillStyle=C.ink;const x=X[i]+140+(X[i+1]-X[i]-280)*k;g.fillRect(x-14,Y+61,28,18)}
  const plan=(cx,cy,z,al)=>{g.globalAlpha=al;g.lineWidth=3;g.strokeStyle=C.mut;for(const[,,p]of S.ref){if(p.every(q=>Math.abs(q[2]-p[0][2])<.01)||Math.min(...p.map(q=>q[2]))>1)continue;g.beginPath();g.moveTo(cx+(p[0][0]-7)*z,cy-(p[0][1]-4)*z);g.lineTo(cx+(p[1][0]-7)*z,cy-(p[1][1]-4)*z);g.stroke()}
   g.globalAlpha=1;for(const[n,c]of[['S',C.ok],['R',C.ink],['D',C.track]]){const p=S.nodes[n];g.fillStyle=c;g.beginPath();g.arc(cx+(p[0]-7)*z,cy-(p[1]-4)*z,7,0,7);g.fill()}};
  plan(X[0],Y+70,17.5,1);plan(X[1],Y+70,17.5,.45);
  {const z=17.5,p=n=>[X[1]+(S.nodes[n][0]-7)*z,Y+70-(S.nodes[n][1]-4)*z],a=p('R'),b=p('D'),top=Y+70-4*z,bot=Y+70+4*z;g.strokeStyle='#c4b1ff';g.lineWidth=2.5;const pr=i===1?D.ease((u-1)/.6):1;
   for(const r of[[a,b],[a,[(a[0]+b[0])/2,top],b],[a,[(a[0]+b[0])/2,bot],b]]){const L=r.slice(1).map((q,j)=>Math.hypot(q[0]-r[j][0],q[1]-r[j][1]));let left=L.reduce((x,y)=>x+y)*pr;g.beginPath();g.moveTo(...r[0]);for(let j=0;j<L.length&&left>0;j++){const f=Math.min(1,left/L[j]);g.lineTo(r[j][0]+(r[j+1][0]-r[j][0])*f,r[j][1]+(r[j+1][1]-r[j][1])*f);left-=L[j]}g.stroke()}}
  [['S–R','66.7'],['R–D open','61.2'],['R–D shut','78.0'],['S–D','77.2']].forEach(([a,b],j)=>{const y=Y+12+j*44;D.text(g,a,X[2]-128,y,{size:28});D.text(g,b+' dB',X[2]+130,y,{size:28,color:j===2?C.late:C.ink,align:'right',font:MONO})});
  {const r=D.rng(3);for(let a=0;a<4;a++){const y=Y+10+a*40;g.strokeStyle=C.line;g.lineWidth=2;g.beginPath();g.moveTo(X[3]-125,y);g.lineTo(X[3]+125,y);g.stroke();for(let j=0;j<11;j++){const x=X[3]-120+((j*23+r()*16-t*22)%240+240)%240;g.fillStyle=[C.ok,C.ink,C.lost,C.load][a];g.fillRect(x-4,y-9,r()*9+4,18)}}}
  g.strokeStyle=C.dim;g.lineWidth=2;g.beginPath();g.moveTo(X[4]-100,Y-10);g.lineTo(X[4]-100,Y+150);g.stroke();
  G.forEach((n,j)=>{const[d,l,h]=ST.contrasts[n+'|fixed|d100|t100'],x=v=>X[4]-100+v*44,y=Y+2+j*34;g.strokeStyle=C.track;g.lineWidth=4;g.beginPath();g.moveTo(x(l),y);g.lineTo(x(h),y);g.stroke();g.fillStyle=C.track;g.beginPath();g.arc(x(d),y,7,0,7);g.fill()});
  [['Room model','walls, doors and','five radios, in code'],['Ray tracing','a million samples','per source, 5.19 GHz'],['Signal loss','fixed table, one','switch at the event'],['Packets','802.11ax frames,','queues, controller'],['Statistics','paired differences,','4,000 resamples']].forEach(([a,b,c],j)=>{D.text(g,a,X[j],Y+238,{size:38,weight:700,color:C.ink,align:'center',font:DISP});D.text(g,b,X[j],Y+282,{size:29,align:'center'});D.text(g,c,X[j],Y+318,{size:29,align:'center'});if(i===j){g.fillStyle=C.ok;g.fillRect(X[j]-40,Y+340,80,6)}})};
const grid=(cv,t,n)=>{const{g}=cv;cv.clear();const cond=['healthy','obstruction','relay load','other sender'],X0=262,cw=292,ph=(cw-26)/50,hl=n===2&&!ov();
  ['G7 apartment','G8 office','G9 corridor','G10 two floors','G11 metal hall'].forEach((n,i)=>D.text(g,n,X0+i*cw,28,{size:30,color:C.ink,weight:600}));
  for(let r=0;r<2;r++){const y0=52+r*222;g.globalAlpha=1;D.text(g,r?'Minstrel':'MCS 5',0,y0+28,{size:29,color:C.ink,weight:600});
   cond.forEach((c,j)=>{const y=y0+j*48;g.globalAlpha=1;D.text(g,c,248,y+27,{size:26,align:'right'});if(r===0&&j===0)0;
    for(let i=0;i<5;i++)for(let p=0;p<5;p++)for(let k=0;k<10;k++){const q=D.ease((t-.1-i*.16-r*.35-j*.05-k*.01)/.3);if(q<=0)continue;const x=X0+i*cw+(p*10+k)*ph+p*2,sel=i===1&&r===0&&j===2&&(p===1||p===2);g.globalAlpha=q*(hl&&!sel?.16:1);g.fillStyle=C[ORD[p]];g.fillRect(x,y,ph-1.6,35*q)}})}
  g.globalAlpha=1;let x=X0;for(const p of ORD){g.fillStyle=C[p];g.fillRect(x,508,24,24);D.text(g,D.PN[p],x+36,530,{size:30,color:C.ink});x+=170}D.text(g,'ten paired runs each',x+6,530,{size:28});
  if(hl){const y=52+2*48,a=X0+cw+13.4*ph+2,b=X0+cw+23.4*ph+4;g.strokeStyle=C.ink;g.lineWidth=3;for(const p of[1,2])g.strokeRect(X0+cw+(p*10+3)*ph+p*2-3,y-5,ph+5,45);g.beginPath();g.moveTo(a,y+40);g.lineTo(a,y+58);g.lineTo(b,y+58);g.lineTo(b,y+40);g.stroke();
   g.fillStyle=C.panel;g.fillRect(X0+cw-20,y+66,860,96);D.text(g,'A pair: same random seed, same moment of failure.',X0+cw,y+106,{size:31,color:C.ink});D.text(g,'Only the rate rule differs.',X0+cw,y+146,{size:31,color:C.ink})}};
D.add({id:'method',title:'How the study was run',steps:3,A:{t:30},
 html:`<h1 id="mth"></h1><div class="abs" data-s="0-0" id="mt0" style="left:96px;top:220px"></div><div class="abs" data-s="1" id="mt1" style="left:96px;top:190px"></div>
 <p class="abs lead" data-s="0-0" style="left:96px;top:866px;width:1700px;font-size:36px">The rays are computed once. No machine learning, and any run can be repeated from its number.</p>
 <div class="abs" data-s="3" style="left:96px;top:756px;width:1728px;display:grid;grid-template-columns:repeat(4,1fr);gap:40px;border-top:2px solid var(--line);padding-top:22px">
 ${[['Frozen first','Rules and thresholds were fixed before evaluation.'],['Replayed','All 44,000 rate decisions match a second, Python version.'],['Recounted','60 of 60 intervals rebuilt from raw packet counters.'],['One change','The G11 check was relaxed after validation, before evaluation.']].map(([a,b],i)=>`<div><p style="font:700 37px/1.2 var(--disp);color:${i===3?C.late:C.ink}">${a}</p><p class="note" style="margin-top:8px">${b}</p></div>`).join('')}</div>`,
 src:[['recorded','One mark is one archived 96 s run. Another 750 control and 235 validation runs are not drawn.']],
 init(el,s){s.a=D.canvas($('#mt0',el),1728,620);s.b=D.canvas($('#mt1',el),1728,545)},
 step(n){const was=this.n||0;this.n=n;if(!(n>1&&was>0))this.time=0;$('#mth',this.el).textContent=n<1?'From a room to a result':'2,000 runs, matched in pairs'},
 draw(){if(ov())grid(this.b,99,3);else this.frame(6)},frame(t){if(D.reduced)t=99;if((this.n||0)<1)pipe(this.a,D.reduced?6:t);else grid(this.b,t,this.n)}});

/* scenes ----------------------------------------------------------- */
const OB={G7:'A steel door closes.',G8:'A metal shelf is rolled into the path.',G9:'A steel fire door closes.',G10:'A shutter covers the stair opening.',G11:'A concrete block moves into the path.'};
D.add(D.gl({id:'scenes',title:'Five ray-traced scenes',steps:1,A:{t:30},always:true,
 html:`<div class="abs view" id="v3" style="left:0;top:130px;width:1320px;height:800px"></div><h1>Five rooms, the same controller</h1>
 <div class="abs" style="left:1340px;top:168px;width:484px"><div id="v3a" class="scn"></div>
 <p id="v3t" style="font:700 46px/1.1 var(--disp);margin-top:30px"></p><p class="lead" id="v3d" style="margin-top:8px;min-height:88px;font-size:31px"></p>
 <table style="width:100%;margin-top:10px"><thead><tr><th></th><th>Clear</th><th>Blocked</th></tr></thead><tbody id="v3r"></tbody></table><p class="note" id="v3n" style="margin-top:14px;min-height:120px"></p></div>
 <div class="abs seg" id="v3c" style="left:96px;top:944px"></div><div class="abs seg" id="v3b" style="left:1340px;top:944px"></div>`,
 src:[['recorded','Walls, radios and losses. Surface finish, grey-blue furniture and stairs are decoration and were not simulated. Packets are illustrative.']],
 init(el,s){const v=D.view;s.id3='G7';
  s.setScene=D.seg($('#v3a',el),'',G.map(k=>[k,`${k} ${D.SN[k]}`]),'G7',k=>{s.id3=k;v.mode='persp';v.load(k);s.setView('persp',false);s.info()});
  s.setView=D.seg($('#v3b',el),'',[['persp','3D'],['top','Top'],['side','Side']],'persp',m=>v.view(m));
  const c=$('#v3c',el),tg=(t,k,f)=>D.btn(c,t,b=>{v.show(k,!v[k]);b.classList.toggle('on',v[k]);f&&f()},v[k]);
  s.bo=D.btn(c,'Block',()=>s.obs(!v.obs));D.btn(c,'Replay',()=>{v.obstruct(false,true);s.obs(true)});
  s.tg=[[tg('Traffic','traffic'),'traffic'],[tg('Other sender','other'),'other'],[tg('Labels','labels'),'labels'],[tg('Rays','ray',()=>s.info()),'ray']];D.btn(c,'Reset camera',()=>{v.spin=true;s.setView('persp')});
  s.obs=o=>{v.obstruct(o);s.bo.classList.toggle('on',o);s.info()};
  s.info=()=>{const S=SC[s.id3],L=ST.links[s.id3];$('#v3t',el).textContent=`${D.SN[s.id3]}, ${S.size[0]} × ${S.size[1]} m`;$('#v3d',el).textContent=OB[s.id3];
   const r=(n,a,b)=>`<tr><td>${n}</td><td class="mono" style="color:${v.obs?C.mut:C.ink}">${a}</td><td class="mono" style="color:${v.obs?C.late:C.mut}">${b}</td></tr>`;
   $('#v3r',el).innerHTML=r('Loss R–D, dB',L.RD[0].toFixed(1),L.RD_obs[0].toFixed(1))+r('SNR, dB',L.RD[1].toFixed(1),L.RD_obs[1].toFixed(1));const e=S.lossImp.SD-S.lossRef.SD;
   $('#v3n',el).innerHTML=v.ray?'Example rays: the straight line and single mirror bounces. The solver kept losses, not ray paths.':`The obstruction adds <b>${(L.RD_obs[0]-L.RD[0]).toFixed(1)} dB</b>.`+(e>5?` Ray tracing also adds ${e.toFixed(1)} dB to the direct S–D path, which ns-3 does not use.`:'')}},
 enter(){const v=D.view;v.labels=true;v.mount($('#v3',this.el),1320,800,{});v.traffic=true;v.other=false;v.ray=false;v.mode='persp';v.obs=false;v.load(this.id3);this.setView('persp',false);this.tg.forEach(([b,k])=>b.classList.toggle('on',v[k]));this.bo.classList.remove('on');this.info()},
 restart(){D.view.obstruct(false,true);this.setView('persp');if(D.step)this.obs(true)},reset(){D.view.show('ray',false);this.setScene('G7');this.obs(false)},skip(){D.view.skip()},
 step(n){this.obs(n>=1)},frame(t,dt){D.view.frame(dt)}}));

/* finding A -------------------------------------------------------- */
const V=ST.v10,ARM=[['wall','weak link',C.late,.5],['relay','busy relay',C.load,.25],['external','other sender',C.lost,.25]];
D.add({id:'finding-a',title:'Finding A: a correct cause, a worse action',steps:3,A:{t:40},B:{t:40},
 html:`<h1 id="fah"></h1><div class="abs" id="fa" style="left:96px;top:190px"></div>
 <p class="abs" data-s="3" style="left:96px;top:892px;width:1728px;font:600 40px/1.25 var(--disp);border-top:2px solid var(--line);padding-top:22px">A label is worth only as much as the action tied to it.</p>`,
 src:[['derived','Study V10, known setup C, 20 paired runs per cause, one 25% cut for two bursts, 24 s fault.']],
 init(el,s){s.cv=D.canvas($('#fa',el),1728,690);s.st={}},enter(){this.st={}},restart(){this.st={};for(let i=1;i<=D.step;i++)this.st[i]=i===D.step?0:-9},draw(){this.paint(99,true)},
 step(n){this.n=n;for(let i=1;i<=3;i++)if(n<i)delete this.st[i];else if(!(i in this.st))this.st[i]=this.time;$('#fah',this.el).innerHTML=n<2?'The sender named the cause correctly, 60 times out of 60':n<3?'On a weak link, the correct rule was the worse rule':`Always right about the cause. <span style="color:${C.late}">23% less data on time.</span>`},
 skip(){this.time=99;for(const i in this.st)this.st[i]=-9},frame(t){this.paint(D.reduced?99:t,D.reduced)},
 paint(t,full){if(full)t=99;const{g}=this.cv;this.cv.clear();const N=ov()?3:this.n||0,at=i=>N<i?0:full?1:D.ease((t-(this.st[i]??1e9))/.9);
  ARM.forEach(([,name,c],a)=>{const y=10+a*190;D.text(g,name,0,y+24,{size:36,weight:600,color:C.ink});for(let i=0;i<20;i++){const k=D.ease((t-.1-a*.25-i*.025)/.3),x=(i%10)*46,yy=y+46+Math.floor(i/10)*46;g.globalAlpha=.15+.85*k;g.fillStyle=c;g.fillRect(x,yy,38,38);if(k>.6){g.strokeStyle=C.bg;g.lineWidth=5;g.beginPath();g.moveTo(x+9,yy+20);g.lineTo(x+17,yy+28);g.lineTo(x+30,yy+11);g.stroke()}g.globalAlpha=1}});
  D.text(g,'All labels correct, 20 runs each',0,618,{size:31});
  const a1=at(1);if(a1>0){g.globalAlpha=a1;D.text(g,'The usual rule',590,618,{size:31});ARM.forEach(([a,,c],i)=>{const y=100+i*190,hold=i===0;g.strokeStyle=c;g.lineWidth=6;g.beginPath();g.moveTo(480,y);g.lineTo(480+84*a1,y);g.stroke();D.text(g,hold?'hold at 50':'cut to 37.5',590,y+2,{size:50,weight:700,color:hold?C.late:C.ink,font:DISP});D.text(g,'Mbit/s',590,y+38,{size:28})});g.globalAlpha=1}
  const a2=at(2),a3=at(3),x0=960;
  if(a2>0&&a3<1){g.globalAlpha=Math.min(1,a2*2)*(1-a3);D.text(g,'Weak link, the same 20 runs. On time, Mbit/s',x0,32,{size:31});[['hold',V['wall|joint'],C.late],['cut',V['wall|blind'],C.ok]].forEach(([l,v,c],i)=>{const y=60+i*122;g.fillStyle=c;g.fillRect(x0,y,v*400*a2,96);D.text(g,l,x0+22,y+62,{size:40,weight:700,color:'#0a0f1a',font:DISP});D.text(g,v.toFixed(2),x0+v*400*a2+20,y+64,{size:46,weight:700,color:C.ink,font:DISP})});
   D.text(g,'Sending less let nearly twice as much arrive in time.',x0,360,{size:31,color:C.ink});D.text(g,'The counters do not show which part came from',x0,418,{size:29});D.text(g,'shorter queues and which from fewer retries.',x0,456,{size:29});g.globalAlpha=1}
  if(a3>0){g.globalAlpha=a3;D.text(g,'All causes together, Mbit/s on time',x0,26,{size:31});const s=400;
   [['Name the cause first','joint'],['Always cut','blind'],['Never react','fixed']].forEach(([l,p],i)=>{const y=94+i*143;let x=x0,sum=0;D.text(g,l,x0,y-14,{size:31,weight:600,color:i===2?C.mut:C.ink});for(const[a,,c,w]of ARM){const v=V[a+'|'+p]*w*a3;sum+=V[a+'|'+p]*w;g.globalAlpha=a3*(i===2?.45:1);g.fillStyle=c;g.fillRect(x,y,v*s-3,70);x+=v*s}g.globalAlpha=a3;D.text(g,sum.toFixed(2),x+16,y+52,{size:46,weight:700,color:i===2?C.mut:C.ink,font:DISP})});
   let lx=x0;for(const[,n,c,w]of ARM){g.fillStyle=c;g.fillRect(lx,506,24,24);D.text(g,`${n}, ${w*100}%`,lx+34,528,{size:27});lx+=n.length*13+130}
   D.text(g,'Difference −0.357, 95% interval −0.390 to −0.326.',x0,582,{size:30,color:C.ink});D.text(g,'The whole gap comes from the weak-link runs.',x0,624,{size:30});D.text(g,'Cutting has a price: 1.2 Mbit/s less total goodput.',x0,666,{size:30});g.globalAlpha=1}}});

/* policies --------------------------------------------------------- */
const PO=[['fixed','Never changes.','Full volume if healthy','No reaction when data is late'],
 ['d100','At the first alarm, cuts once for two bursts. Then straight back to 50.','Little lost after the fault','Blind if the fault continues'],
 ['track','At an alarm, cuts by the warnings. Climbs 6.25 after two clean cycles.','Follows the fault to its end','Five or more cycles to get back'],
 ['hard','Any warning means 25. Same slow climb.','Ahead of Track in mixed faults','Many needless cuts if healthy'],
 ['simple','Looks at the round-trip ratio instead of the 100 ms limit.','Ahead of Track in some faults','Needless cuts if healthy']];
D.add({id:'policies',title:'Five rate rules, one recorded fault',steps:1,A:{t:35},
 html:`<h1>Five rules, the same fault</h1><div class="abs" id="pol" style="left:96px;top:176px"></div>
 <div class="abs" style="left:96px;top:232px;width:640px">${PO.map(([k,a])=>`<div style="height:138px;display:grid;grid-template-columns:170px 1fr;align-items:center;border-top:1.5px solid var(--line)"><p style="font:700 42px/1 var(--disp);color:${C[k]}">${D.PN[k]}</p><p style="font-size:29px;line-height:1.25">${a}</p></div>`).join('')}</div>
 <div class="abs" data-s="1" style="left:1410px;top:232px;width:414px">${PO.map(([,,g,b])=>`<div style="height:138px;display:flex;flex-direction:column;justify-content:center;gap:6px;border-top:1.5px solid var(--line);font-size:27px;line-height:1.2"><p style="color:${C.ok}">${g}</p><p style="color:${C.late}">${b}</p></div>`).join('')}</div>
 <p class="abs note" style="left:96px;top:934px;width:1728px">“Fixed” is an application that always sends at 50 Mbit/s. “MCS 5” is a radio setting. They are separate things.</p>`,
 src:[['recorded','Scene G7, MCS 5, other sender active, run 62001. Strengths and weaknesses summarize the full study.']],
 init(el,s){s.cv=D.canvas($('#pol',el),1280,750)},restart(){this.time=0},step(){},draw(){this.paint(99)},frame(t){this.paint(D.reduced?99:t)},
 paint(t){const{g}=this.cv;this.cv.clear();const x0=672,w=590,X=c=>x0+c*w/16,h=t*3.2,R=ORD.map(p=>ST.runs[`G7|fixed|external|${p}|62001`]),on=R[0].o/6000;
  g.fillStyle='#16213a';g.fillRect(X(on),50,w*6/16,694);D.text(g,'fault, 36 s',X(on+3),36,{size:28,align:'center'});D.text(g,'sending rate',x0,36,{size:28});
  R.forEach((r,i)=>{const y=56+i*138,H=112,Y=v=>y+10+H*(1-v/56);g.strokeStyle=C.line;g.lineWidth=1.5;g.beginPath();g.moveTo(x0,Y(0));g.lineTo(x0+w,Y(0));g.stroke();g.beginPath();g.save();g.rect(x0,y-10,Math.max(0,X(Math.min(16,h))-x0),150);g.clip();g.fillStyle=C[ORD[i]];
   r.rate.forEach((v,k)=>{g.globalAlpha=.9;g.fillRect(X(k)+1.5,Y(v),w/16-3,Y(0)-Y(v))});g.globalAlpha=1;
   let last=-1;r.rate.forEach((v,k)=>{if(v!==last&&(k===0||k>3)){const tx=v>=43?'#0a0f1a':'#0a0f1a';if(v===50||v===25)D.text(g,String(v),X(k)+(w/32),Y(0)-10,{size:25,weight:700,color:tx,align:'center',font:MONO});last=v}});g.restore()});
  if(h<16){g.strokeStyle=C.ink;g.lineWidth=3;g.beginPath();g.moveTo(X(h),50);g.lineTo(X(h),744);g.stroke()}}});

/* recorded replay -------------------------------------------------- */
const CORE=['healthy','wall','relay','external'],CN={healthy:'No fault',wall:'Obstruction',relay:'Busy relay',external:'Other sender',missing:'No reports',mixed:'Mixed',hidden:'Moved competitor',ext10:'Other, 10 Mbit/s',ext25:'Other, 25',ext55:'Other, 55'};
const AK=Object.keys(CN),isC=a=>!CORE.includes(a),key=(q,p)=>[q.sc,q.ra,q.arm,p,q.id].join('|');
const OFF=v=>v*4/6;
const FLOW={
 track:{warn:['Count warnings','over 100 ms?','report under 95%?'],out:[['none','Wait one clean cycle,','then add 6.25'],['one','Cap at 37.5'],['both','Cap at 25']]},
 hard:{warn:['Any warning,','or just alarmed?','100 ms, 95%'],out:[['no','Wait one clean cycle,','then add 6.25'],null,['yes','Cap at 25']]},
 simple:{warn:['Look again','ratio still over 1.403?','report under 95%?'],out:[['neither','Wait one clean cycle,','then add 6.25'],['ratio','Cap at 37.5'],['report','Cap at 25']]},
 d100:{warn:['First alarm only','over 100 ms?','report under 95%?'],out:[['after','Back to 50 at once'],['one','37.5 for two bursts'],['both','25 for two bursts']]},
 fixed:{warn:['No decision','the rate never changes',''],out:[null,null,null]}};
const say=(p,r,i)=>{const w=ST.reasons[r.why[i]],n=r.n[i],v=r.rate[i],hi=r.f[i]&1;
 if(p==='fixed')return'Fixed ignores every measurement and keeps 50.';
 if(p==='d100')return w==='pulse'?(v===50?`First alarm. D100 cuts to ${n} for two bursts.`:`Second and last reduced burst. D100 will not react again.`):v<50?'The two bursts are over. Back to 50, whatever the path looks like.':r.al>=0&&i>r.al&&hi?'The path is still bad, but D100 has used its one reaction.':i<3?'Learning the normal round trip.':'No alarm yet. Keep 50.';
 switch(w){case'baseline':return'First three cycles: learn the normal round trip.';case'watch':return hi?'High once. Wait for a second high cycle before acting.':'The ratio is normal. Keep the rate.';
 case'cap50':return p==='hard'?(v<50?'A warning. Hard stays at or returns to 25.':'Alarm. Hard goes straight to 25.'):p==='simple'?'The report is short. Cap at 25.':n<v?'Second high cycle, both warnings on. Remove 12.5 twice: 25.':'Both warnings again. Stay at 25.';
 case'cap75':return n<v?(p==='simple'?'The ratio is still high. Cap at 37.5.':'One warning. Cap at 37.5.'):`A warning remains. The cap is 37.5 and the rate is ${v}, so it stays.`;
 case'settle':return v===50?'Alarm, but no warning. The rate stays at 50.':'First clean cycle. Wait for one more.';case'raise':return`Clean again. Add 6.25 and go to ${n}.`;
 case'wait':return'The report is missing. Change nothing for one cycle.';case'fallback':return'Two or more reports missing. Cap at 37.5 without knowing why.'}return''};
D.say=say;
D.add({id:'replay',title:'Recorded replay: controller in action',steps:3,always:true,A:{t:55},B:{t:40,steps:2},
 html:`<h1 id="rph" style="top:52px;font-size:56px"></h1><p class="abs lead" id="rpq" style="left:96px;top:124px;width:1280px;font-size:31px"></p>
 <div class="abs seg" style="right:96px;top:60px" id="rpv"></div>
 <div class="abs" id="rpc" style="left:96px;top:186px"></div><div class="abs" id="rpd" style="left:1330px;top:190px;width:494px"></div>
 <p class="abs" id="rps" style="left:96px;top:868px;width:1728px;font:600 35px/1.2 var(--disp)"></p>
 <div class="abs" id="rpx" style="left:96px;top:922px;width:1728px"><input type="range" id="rpr" min="0" max="16" step="0.01" value="0" aria-label="Position in the recorded run"></div>
 <div class="abs seg" id="rpt" style="left:96px;top:962px;width:1728px"></div>
 <div class="abs" id="rpm" style="left:96px;top:180px;width:1728px;height:676px;background:#121b2b;border:1.5px solid var(--line);border-radius:8px;padding:26px 34px;display:none;z-index:6"></div>`,
 init(el,s){s.q={sc:'G7',ra:'fixed',arm:'relay',id:62001,a:'track',b:'d100'};s.pos=0;s.to=0;s.run=false;s.sp=1;s.vw='cmp';s.cv=D.canvas($('#rpc',el),1728,676);
  s.setV=D.seg($('#rpv',el),'',[['cmp','Compare two rules'],['alg','Inside one decision']],'cmp',v=>{s.vw=v;s.layout()});
  const c=$('#rpt',el),b=(t,f,k)=>{const x=D.btn(c,t,f);if(k)x.classList.add(k);return x};
  s.bp=b('Play',()=>{if(s.run)s.run=false;else{if(s.pos>=15.999)s.pos=0;s.to=16;s.run=true}},'pri');s.bp.style.width='130px';
  b('Cycle back',()=>s.seek(Math.max(0,Math.ceil(s.pos-.01)-1)));b('Cycle forward',()=>s.seek(Math.min(16,Math.floor(s.pos+.01)+1)));
  s.je=b('To the fault',()=>s.seek(s.ev()[0]));s.ja=b('First alarm',()=>s.seek(s.r('a').al+.02));s.jr=b('Recovery',()=>s.seek(s.ev()[1]));
  s.spd=D.seg(c,'',[[.5,'0.5×'],[1,'1×'],[2,'2×'],[4,'4×']],1,v=>s.sp=+v);b('Choose run',()=>s.menu());
  const rg=$('#rpr',el);s.rg=rg;rg.oninput=()=>{s.run=false;s.pos=+rg.value;s.paint()};rg.onchange=()=>rg.blur();
  s.buildMenu();s.load();s.layout()},
 r(w){return ST.runs[key(this.q,this.q[w])]},ev(){const o=this.r('a').o/6000;return[o,o+6]},
 seek(p){this.run=false;this.pos=Math.max(0,Math.min(16,p));this.paint()},
 buildMenu(){const s=this,m=$('#rpm',s.el),row=(t)=>{const d=document.createElement('div');d.style.cssText='display:grid;grid-template-columns:200px 1fr;align-items:center;margin-bottom:17px';d.innerHTML=`<p class="lead" style="font-size:30px">${t}</p>`;const h=document.createElement('div');d.appendChild(h);m.appendChild(d);return h};
  const up=()=>{s.load();s.seek(0)};
  s.m1=D.seg(row('Scene'),'',G.map(g=>[g,`${g} ${D.SN[g]}`]),s.q.sc,v=>{s.q.sc=v;up()});s.m2=D.seg(row('Radio'),'',[['fixed','Fixed MCS 5'],['minstrel','Minstrel-HT']],s.q.ra,v=>{s.q.ra=v;up()});
  s.m3=D.seg(row('Condition'),'',AK.map(a=>[a,CN[a]]),s.q.arm,v=>{s.arm(v);up()});
  const h=row('Run number');h.className='seg';D.btn(h,'−',()=>{s.idn(-1);up()}).setAttribute('aria-label','Previous run');s.idl=document.createElement('b');s.idl.className='mono';s.idl.style.cssText='font-size:32px;width:130px;text-align:center';h.appendChild(s.idl);D.btn(h,'+',()=>{s.idn(1);up()}).setAttribute('aria-label','Next run');
  const P=ORD.map(p=>[p,D.PN[p],C[p]]);s.m4=D.seg(row('First rule'),'',P,s.q.a,v=>{s.q.a=v;up()});s.m5=D.seg(row('Second rule'),'',P,s.q.b,v=>{s.q.b=v;up()});
  const f=row('');f.className='seg';const x=D.btn(f,'Show this run',()=>{s.menu(false);s.pos=0;s.to=16;s.run=true});x.classList.add('pri');D.btn(f,'Default run',()=>{s.def();up()});
  const n=document.createElement('p');n.className='note';n.id='rpmn';m.appendChild(n)},
 arm(a){const q=this.q,was=isC(q.arm);q.arm=a;if(isC(a)){q.ra='fixed';if(!was)q.id=62101}else if(was)q.id=62001},
 idn(d){const q=this.q,b=isC(q.arm)?62101:62001,n=isC(q.arm)?5:10;q.id=b+(q.id-b+n+d)%n},
 def(){Object.assign(this.q,{sc:'G7',ra:'fixed',arm:'relay',id:62001,a:'track',b:'d100'})},
 menu(v){const m=$('#rpm',this.el);v=v===undefined?m.style.display==='none':v;m.style.display=v?'block':'none';if(v)this.run=false},
 load(){const s=this,q=s.q,el=s.el;s.m1(q.sc,false);s.m2(q.ra,false);s.m3(q.arm,false);s.m4(q.a,false);s.m5(q.b,false);s.m2.enable('minstrel',!isC(q.arm));s.idl.textContent=q.id;
  $('#rpmn',el).textContent=isC(q.arm)?'This control was run with fixed MCS 5 only, with five run numbers.':'Archived for both radios, with ten run numbers.';
  $('#rpq',el).textContent=`${D.SN[q.sc]} ${q.sc}, ${q.ra==='fixed'?'MCS 5':'Minstrel-HT'}, ${CN[q.arm].toLowerCase()}, run ${q.id}. Same seed and same fault for both rules.`;
  const ra=s.r('a'),rb=s.r('b'),o=s.ev();s.cum=[0];for(let i=0;i<16;i++)s.cum.push(s.cum[i]+6*(ra.t[i]-rb.t[i]));
  s.ja.disabled=ra.al<0;s.je.disabled=s.jr.disabled=q.arm==='healthy';s.has=q.arm!=='healthy';
  s.rg.style.setProperty('--a',s.has?o[0]/16*100+'%':'0%');s.rg.style.setProperty('--b',s.has?o[1]/16*100+'%':'0%');s.paint()},
 layout(){const a=this.vw==='alg';$('#rpd',this.el).style.display=a?'block':'none';this.paint()},
 step(n){const s=this;if(!ov())s.menu(false);if(n<3&&s.vw==='alg')s.setV('cmp');const[a,b]=s.ev();
  if(n===0){s.pos=0;s.to=s.has?a-.02:3;s.run=!D.reduced;if(D.reduced)s.pos=s.to}
  else if(n===1){if(s.pos>a+.1||s.pos<a-.4)s.pos=Math.max(0,a-.4);s.to=b-.02;s.run=!D.reduced;if(D.reduced)s.pos=s.to}
  else if(n===2){if(s.pos>b+.1||s.pos<a)s.pos=b;s.to=16;s.run=!D.reduced;if(D.reduced)s.pos=16}
  else{s.setV('alg');s.pos=Math.max(0,(s.r('a').al>=0?s.r('a').al:3))+.02;s.run=false}s.paint()},
 skip(){if(this.run){this.pos=this.to;this.run=false;this.paint()}},reset(){this.def();this.spd(1);this.load()},restart(){},
 enter(){this.menu(false)},snap(){this.pos=12;this.paint()},draw(){this.paint()},
 frame(t,dt){const s=this;if(s.run&&dt){s.pos=Math.min(s.to,s.pos+dt*s.sp*(s.vw==='alg'?.35:.5));if(s.pos>=s.to)s.run=false;s.paint()}else if(s.shown!==s.run)s.paint()},
 paint(){const s=this,el=s.el;if(!s.cv||!s.cum)return;s.shown=s.run;s.bp.textContent=s.run?'Pause':'Play';s.rg.value=s.pos;s.rg.style.setProperty('--p',s.pos/16*100+'%');
  s.cv.clear();if(s.vw==='cmp')s.cmp();else s.alg()},
 cmp(){const s=this,{g}=s.cv,q=s.q,A=s.r('a'),B=s.r('b'),i=Math.min(15,Math.floor(s.pos)),[e0,e1]=s.ev(),inE=s.has&&s.pos>=e0&&s.pos<e1,nA=D.PN[q.a],nB=D.PN[q.b],same=q.a===q.b;
  [[q.a,A,0],[q.b,B,176]].forEach(([p,r,y])=>s.lane(p,r,y,i,inE));
  /* rate chart */
  const y0=420,h=200,w=760,chart=(x0,t,mx,tick)=>{const X=c=>x0+c/16*w;if(s.has){g.fillStyle='#16213a';g.fillRect(X(e0),y0,X(Math.min(16,e1))-X(e0),h)}D.text(g,t,x0,y0-22,{size:29,weight:600,color:C.ink});tick.forEach(([v,yy])=>{g.strokeStyle=v===0?C.dim:'#22304a';g.lineWidth=v===0?2.5:1.5;g.beginPath();g.moveTo(x0,yy);g.lineTo(x0+w,yy);g.stroke();D.text(g,String(v<0?'−'+-v:v),x0-12,yy+9,{size:26,align:'right',font:MONO})});for(const c of[0,4,8,12,16])D.text(g,c*6+(c===16?' s':''),X(c),y0+h+38,{size:26,align:c===16?'right':'center',font:MONO});return X};
  const YR=v=>y0+h-v/56*h,X=chart(60,'Sending rate, Mbit/s',56,[[0,YR(0)],[25,YR(25)],[50,YR(50)]]);
  for(const[p,r,o]of[[q.b,B,3],[q.a,A,-3]]){g.strokeStyle=C[p];g.lineWidth=7;g.beginPath();for(let k=0;k<=i;k++){const x1=X(k),x2=X(Math.min(k+1,s.pos)),y=YR(r.rate[k])+o;k?g.lineTo(x1,y):g.moveTo(x1,y);g.lineTo(x2,y)}g.stroke()}
  /* cumulative lead */
  const mx=Math.max(20,...s.cum.map(Math.abs)),st=mx>200?200:mx>80?100:mx>40?50:20,lim=Math.ceil(mx/st*1.02)*st,YL=v=>y0+h/2-v/lim*h/2,X2=chart(1728-w,`On-time data: ${nA} ahead by, Mbit`,lim,[[lim,YL(lim)],[0,YL(0)],[-lim,YL(-lim)]]);
  const val=s.cum[i]+(s.cum[i+1]-s.cum[i])*(s.pos-i);g.lineWidth=7;const P=[];for(let k=0;k<=i;k++)P.push([k,s.cum[k]]);P.push([s.pos,val]);
  g.beginPath();g.moveTo(X2(0),YL(0));P.forEach(([c,v])=>g.lineTo(X2(c),YL(v)));g.lineTo(X2(s.pos),YL(0));g.closePath();g.globalAlpha=.2;g.fillStyle=val<0?C.late:C.ok;g.fill();g.globalAlpha=1;g.strokeStyle=C.ink;g.beginPath();P.forEach(([c,v],k)=>k?g.lineTo(X2(c),YL(v)):g.moveTo(X2(c),YL(v)));g.stroke();
  g.fillStyle=val<0?C.late:C.ok;g.beginPath();g.arc(X2(s.pos),YL(val),11,0,7);g.fill();const rt=s.pos>12.4;D.text(g,D.sign(val,0),X2(s.pos)+(rt?-18:20),YL(val)-20,{size:40,weight:700,color:C.ink,align:rt?'right':'left',font:DISP});
  for(const XX of[X,X2]){g.strokeStyle=C.ink;g.lineWidth=2;g.beginPath();g.moveTo(XX(s.pos),y0);g.lineTo(XX(s.pos),y0+h);g.stroke()}
  const end=s.pos>=15.99,ra=A.rate[i],rb=B.rate[i];
  $('#rph',s.el).textContent=same?`${nA}, recorded`:`Recorded replay: ${nA} and ${nB}`;
  $('#rps',s.el).innerHTML=end?(s.has?`Data sent in the fault: ${nA} <b>${A.s[1].toFixed(2)}</b>, ${nB} <b>${B.s[1].toFixed(2)}</b> Mbit/s on time. Whole run: <b>${A.s[6].toFixed(2)}</b> and <b>${B.s[6].toFixed(2)}</b>.`:`Whole run: ${nA} <b>${A.s[6].toFixed(2)}</b>, ${nB} <b>${B.s[6].toFixed(2)}</b> Mbit/s on time.`):
   s.has&&s.pos<e0?'Before the fault, both rules send at '+(ra===rb?ra+' Mbit/s.':ra+' and '+rb+' Mbit/s.'):inE?(ra===rb?`${q.arm==='missing'?'Reports are lost':'The fault is on'}. Both still send at ${ra}.`:`During the fault, ${nA} sends at <b>${ra}</b> and ${nB} at <b>${rb}</b>.`):s.has?(ra===rb?`The fault is over. Both send at ${ra}.`:`The fault is over. ${nA} is at <b>${ra}</b>, ${nB} at <b>${rb}</b>.`):`No fault in this run. ${nA} sends at ${ra}, ${nB} at ${rb}.`},
 /* one network lane. Packet count follows the recorded rate, colours follow the recorded on-time and delivered shares */
 lane(p,r,y,i,inE){const s=this,{g}=s.cv,Y=y+96,X=[270,725,1180],pos=s.pos,arm=s.q.arm;
  D.text(g,D.PN[p],0,y+58,{size:44,weight:700,color:C[p],font:DISP});D.text(g,r.rate[i]+' Mbit/s',0,y+102,{size:34,weight:600,color:C.ink,font:MONO});D.text(g,'sending',0,y+136,{size:27});
  g.strokeStyle=C.line;g.lineWidth=5;g.beginPath();g.moveTo(X[0],Y);g.lineTo(X[2],Y);g.stroke();
  if(inE&&(arm==='wall'||arm==='mixed')){g.fillStyle=C.late;g.fillRect(952,Y-52,20,104)}
  if(inE&&(arm==='external'||arm==='hidden'||arm==='mixed'||arm.startsWith('ext'))){g.strokeStyle=C.lost;g.lineWidth=3;for(let k=0;k<3;k++){const z=((pos*1.7+k/3)%1);g.globalAlpha=.7*(1-z);g.beginPath();g.arc(1010,y+26,12+z*56,0,7);g.stroke()}g.globalAlpha=1;g.fillStyle=C.lost;g.beginPath();g.arc(1010,y+26,10,0,7);g.fill()}
  for(let c=Math.max(0,i-2);c<=i;c++){const n=Math.round(r.rate[c]/50*16),off=OFF(r.rate[c]),a=Math.min(1,r.t[c]/off),b=Math.min(1,r.g[c]/off);
   for(let j=0;j<n;j++){const u=((j*7+3)%n+.5)/n,st=c+(j/n)*.667,k=u<a?0:u<b?1:2,age=pos-st;if(age<0)continue;const hop=.17,wait=k===1?.62:k===2?.3:.02;let x,al=1,col=k===0?C.ok:k===1?C.late:C.lost,yy=Y;
    if(age<hop)x=D.lerp(X[0]+44,X[1]-44,age/hop),col=C.ok;else if(age<hop+wait){if(k===0)continue;const z=(j%8);x=X[1]-62+z*18;yy=Y-62-Math.floor(j/8)*16;g.fillStyle=col;g.fillRect(x-7,yy-6,14,12);continue}
    else if(age<2*hop+wait){const z=(age-hop-wait)/hop;x=D.lerp(X[1]+44,X[2]-44,k===2?z*.6:z);if(k===2)al=1-z}else continue;
    g.globalAlpha=al;g.fillStyle=col;g.fillRect(x-13,yy-8,26,16);g.globalAlpha=1}}
  if(inE&&arm==='relay'){for(let j=0;j<5;j++){const z=(pos*3+j/5)%1;g.fillStyle=C.load;g.fillRect(D.lerp(770,1136,z)-9,Y+20,18,12)}D.text(g,'second flow',918,Y+62,{size:26,align:'center',color:C.load})}
  if(inE&&arm==='missing'){D.text(g,'report lost',918,Y+52,{size:27,align:'center',color:C.lost})}
  ['S','R','D'].forEach((n,k)=>{g.fillStyle=C.bg;g.strokeStyle=k===2?C.track:k?C.ink:C.ok;g.lineWidth=4.5;g.beginPath();g.arc(X[k],Y,34,0,7);g.fill();g.stroke();D.text(g,n,X[k],Y+3,{size:34,weight:700,color:C.ink,align:'center',base:'middle',font:DISP})});
  const off=OFF(r.rate[i]);D.text(g,r.t[i].toFixed(1),1430,y+92,{size:66,weight:700,color:r.t[i]>off*.95?C.ok:C.late,align:'right',font:DISP});D.text(g,'on time, of',1448,y+62,{size:28});D.text(g,off.toFixed(1)+' Mbit/s sent',1448,y+96,{size:28});D.text(g,`round trip ${r.rtt[i].toFixed(0)} ms`,1290,y+138,{size:28,color:r.rtt[i]>100?C.late:C.mut})},
 alg(){const s=this,{g}=s.cv,p=s.q.a,r=s.r('a'),i=Math.min(15,Math.floor(s.pos)),F=FLOW[p],why=ST.reasons[r.why[i]],[e0,e1]=s.ev();
  const miss=why==='wait'||why==='fallback'||(p==='d100'&&why==='pulse'&&r.d[r.al]===null),lv=p==='fixed'?1:why==='baseline'||(why==='base'&&i<3)?0:miss?1:(why==='watch'||why==='base')?2:3;
  const o3=lv<3?-1:why==='settle'||why==='raise'?0:why==='cap75'?1:why==='cap50'?2:why==='pulse'?(r.n[i]===25?2:1):-1,back=p==='d100'&&why==='base'&&r.rate[i]<50;
  const bx=(x,y,w,h,L,on,kind)=>{g.fillStyle=on?(kind==='o'?C.track:'#17364a'):C.panel;g.fillRect(x,y,w,h);g.strokeStyle=on?C.track:C.line;g.lineWidth=on?5:2;g.strokeRect(x,y,w,h);const c=on&&kind==='o'?'#04121a':on?C.ink:C.dim;L=L.filter(Boolean);const big=kind==='o'?27:34,tot=big+(L.length-1)*33;let yy=y+h/2-tot/2+big*.78;L.forEach((t,k)=>{D.text(g,t,x+w/2,yy,{size:k&&kind!=='o'?26:big,weight:k&&kind!=='o'?500:700,color:c,align:'center',font:k&&kind!=='o'?'Red Hat Text':DISP});yy+=k||kind==='o'?33:38})};
  const ar=(x1,y1,x2,y2,on,t,tx,ty)=>{g.strokeStyle=g.fillStyle=on?C.track:C.line;g.lineWidth=on?6:3;g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();const v=x1===x2;g.beginPath();g.moveTo(x2,y2);if(v){g.lineTo(x2-9,y2-14);g.lineTo(x2+9,y2-14)}else{g.lineTo(x2-14,y2-9);g.lineTo(x2-14,y2+9)}g.fill();if(t)D.text(g,t,tx,ty,{size:27,color:on?C.ink:C.dim})};
  const X=[0,312,624,936],w=262,h=132;
  ar(264,66,308,66,lv>=1);ar(576,66,620,66,lv>=2||lv===3,'yes',577,46);ar(888,66,932,66,lv===3||back,'yes',889,46);
  bx(X[0],0,w,h,['Measure','ten round trips','one report'],true);bx(X[1],0,w,h,['Report here?'],lv>=1);bx(X[2],0,w,h,['Alarm on?','ratio over 1.4 twice,','or still reduced'],lv>=2);bx(X[3],0,w,h,F.warn,lv===3||back);
  
  ar(131,h,131,214,lv===0,'cycles 1 to 3',146,184);bx(X[0],218,w,100,['Learn the normal','round trip'],lv===0,'o');
  ar(443,h,443,214,lv===1&&p!=='fixed','no',458,184);bx(X[1],218,w,100,p==='d100'?['If alarmed, 37.5','for two bursts']:p==='fixed'?['Keep 50']:['Wait once,','then cap at 37.5'],lv===1,'o');
  ar(755,h,755,214,lv===2&&!back,'no',770,184);bx(X[2],218,w,100,['Keep the rate'],lv===2&&!back,'o');
  let oy=176;F.out.forEach((o,k)=>{if(!o)return;const on=o3===k||(back&&k===0);g.strokeStyle=on?C.track:C.line;g.lineWidth=on?6:3;g.beginPath();g.moveTo(1216,66);g.lineTo(1216,oy+43);g.lineTo(1198,oy+43);g.stroke();bx(X[3],oy,w,86,o.slice(1),on,'o');oy+=104});
  /* cycle strip */
  const x0=70,W=790,H=150,y0=420,XX=c=>x0+c*W/16,YY=v=>y0+H-v/54*H;if(s.has){g.fillStyle='#16213a';g.fillRect(XX(e0),y0-8,XX(Math.min(16,e1))-XX(e0),H+8);D.text(g,s.q.arm==='missing'?'reports lost':'fault (the sender is not told)',XX(e0)+6,y0-20,{size:27})}
  D.text(g,'rate',0,y0+H/2,{size:28});r.rate.forEach((v,k)=>{g.globalAlpha=k<=i?1:.25;g.fillStyle=C[p];g.fillRect(XX(k)+2,YY(v),W/16-4,YY(0)-YY(v));g.globalAlpha=1});g.strokeStyle=C.ink;g.lineWidth=4;g.strokeRect(XX(i),y0-6,W/16,H+10);
  for(const c of[0,4,8,12,16])D.text(g,c*6+(c===16?' s':''),XX(c),y0+H+38,{size:26,align:'center',font:MONO});
  D.text(g,'Active branch in blue. One column is one six-second cycle.',0,y0+H+86,{size:28});
  const rt=r.rtt[i],x=r.x[i],d=r.d[i],nx=i<15?r.n[i]:null,row=(a,b,c)=>`<tr><td>${a}</td><td class="mono" style="color:${c||C.ink};white-space:nowrap">${b}</td></tr>`,f=r.f[i];
  $('#rpd',s.el).innerHTML=`<p style="font:700 44px/1 var(--disp)"><span style="color:${C[p]}">${D.PN[p]}</span>, cycle ${i+1} of 16</p><table style="width:100%;margin-top:16px;font-size:30px"><tbody>`+
   row('Rate used',r.rate[i])+row('Normal round trip',i<3?'learning':r.b.toFixed(1)+' ms')+row('Round trip now',rt.toFixed(1)+' ms',f&2?C.late:C.ok)+row('Ratio',i<3?'not yet':x<0?'invalid':x.toFixed(2),f&1?C.late:C.ok)+row('Missing from report',d===null?'no report':d.toFixed(2)+'%',d===null?C.lost:f&4?C.late:C.ok)+row('Warnings',i<3?'not yet':d===null?'unknown':((f&2?1:0)+(f&4?1:0))+' of 2',f&6?C.late:C.ok)+row('On time',r.t[i].toFixed(1)+' of '+OFF(r.rate[i]).toFixed(1))+row('Next rate',nx===null?'end of run':nx,nx===null?C.mut:nx<r.rate[i]?C.late:nx>r.rate[i]?C.ok:C.ink)+'</tbody></table>';
  $('#rph',s.el).textContent=`Inside one decision of ${D.PN[p]}`;$('#rps',s.el).textContent=say(p,r,i)},
 src:null});
})();
