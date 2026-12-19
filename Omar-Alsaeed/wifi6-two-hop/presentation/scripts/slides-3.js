(function(){
'use strict';
const D=window.Deck,C=D.C,ST=window.STUDY,$=D.$,$$=D.$$,DISP='Red Hat Display';
const ov=()=>document.body.classList.contains('overview');
const G=D.G=['G7','G8','G9','G10','G11'],RA=D.RA=[['fixed','Fixed MCS 5'],['minstrel','Minstrel-HT']],W8=D.W8={wall:.5,relay:.25,external:.25};
const NUM=['none','one','two','three','four','five','six','seven','eight','nine','ten'];

/* results ---------------------------------------------------------- */
/* filled circle: interval above zero. hollow circle: includes zero. amber diamond: interval below zero */
D.add({id:'results',title:'Results across ten configurations',steps:1,A:{t:40},
 html:`<h1 id="gnh"></h1><div class="abs" id="gnc" style="left:96px;top:162px;width:1728px;display:flex;justify-content:space-between"></div><div class="abs" id="gn" style="left:96px;top:252px"></div>
 <p class="abs lead" id="gnt" style="left:96px;top:916px;width:1728px;font-size:31px"></p>`,
 src:[['derived','Mean of ten paired runs, weights 50/25/25. Descriptive 95% bootstrap intervals, not corrected for many comparisons.']],
 init(el,s){s.ref='d100';s.hl='all';s.zoom='both';s.n=0;const c=$('#gnc',el),r=f=>{f();s.plot()};
  s.set=D.seg(c,'Track minus',[['d100','D100',C.d100],['hard','Hard',C.hard],['simple','Simple',C.simple]],'d100',v=>r(()=>s.ref=v));
  s.setH=D.seg(c,'Show',[['all','All'],['fixed','MCS 5'],['minstrel','Minstrel']],'all',v=>r(()=>s.hl=v));
  s.setZ=D.seg(c,'Period',[['both','Both'],['t100','Fault'],['whole_t100','Full run']],'both',v=>r(()=>s.zoom=v));s.plot()},
 step(n){this.n=n;this.plot();this.time=0},reset(){this.set('d100');this.setH('all');this.setZ('both')},restart(){this.time=0},draw(){this.plot()},
 frame(t){const k=D.reduced?1:D.ease((t-.25)/.9);if(this.k===k)return;this.k=k;$$(this.n?'.ci1':'.ci0',this.el).forEach(l=>{const m=+l.dataset.m,a=+l.dataset.a,b=+l.dataset.b;l.setAttribute('x1',m+(a-m)*k);l.setAttribute('x2',m+(b-m)*k)})},
 plot(){const s=this,el=s.el,get=(g,ra,m)=>ST.contrasts[[g,ra,s.ref,m].join('|')],one=s.zoom!=='both'||(s.n<1&&!ov());
  const all=G.flatMap(g=>RA.flatMap(([r])=>['t100','whole_t100'].map(m=>get(g,r,m)))),lo=Math.floor(Math.min(-.5,...all.map(a=>a[1]))-.2),hi=Math.ceil(Math.max(...all.map(a=>a[2])));
  const W=1728,H=650,y0=56,rh=49,pw=one?1180:590;let b='';const P=[['t100','During the 36 s fault',one?330:290],['whole_t100','Over the full 96 s run, recovery included',one?330:1030]].filter(p=>!one||p[0]===(s.zoom==='both'?'t100':s.zoom));
  P.forEach(([m,t,x0])=>{const pi=m==='t100'?0:1,X=v=>x0+(v-lo)/(hi-lo)*pw,sh=one||pi===0||s.n>=1||ov();b+=`<g style="opacity:${sh?1:0};transition:opacity .4s"><text class="b ink" x="${x0}" y="20" style="font-size:32px">${t}</text>`;
   const st=hi-lo>7?2:1;for(let v=Math.ceil(lo/st)*st;v<=hi;v+=st)b+=`<line class="${v===0?'axis':'grid'}" x1="${X(v)}" x2="${X(v)}" y1="40" y2="${H-72}"/><text class="num" x="${X(v)}" y="${H-38}" text-anchor="middle">${v<0?'−'+-v:v}</text>`;
   b+=`<text x="${X(0)-12}" y="${H-4}" text-anchor="end">${D.PN[s.ref]} better</text><text x="${X(0)+12}" y="${H-4}">Track better, Mbit/s on time</text>`;
   RA.forEach(([ra,rn],ri)=>G.forEach((g,i)=>{const y=y0+ri*(5*rh+26)+i*rh+14,[d,l,h,w]=get(g,ra,m),below=h<0,amb=l<=0&&h>=0,col=below?C.late:amb?C.mut:C.ok,dim=s.hl!=='all'&&s.hl!==ra;
    b+=`<g class="row" style="opacity:${dim?.15:1}" data-t="${g} ${D.SN[g]}, ${rn}|${D.sign(d)} [${D.num(l)}, ${D.num(h)}]|${w}">`;
    if(pi===0||one){if(!i)b+=`<text class="b ink" x="0" y="${y+10}" style="font-size:28px">${ri?'Minstrel':'MCS 5'}</text>`;b+=`<text x="150" y="${y+10}">${g}</text>`}
    b+=`<rect x="${x0-10}" y="${y-rh/2}" width="${pw+120}" height="${rh}" fill="transparent"/><line class="ci${pi}" data-m="${X(d)}" data-a="${X(l)}" data-b="${X(h)}" x1="${X(l)}" x2="${X(h)}" y1="${y}" y2="${y}" stroke="${col}" stroke-width="6"/>${below?`<path d="M${X(d)} ${y-14}L${X(d)+14} ${y}L${X(d)} ${y+14}L${X(d)-14} ${y}Z" fill="${col}"/>`:`<circle cx="${X(d)}" cy="${y}" r="11" fill="${amb?C.bg:col}" stroke="${col}" stroke-width="4.5"/>`}<text class="num" x="${x0+pw+18}" y="${y+10}" style="fill:${amb?C.mut:col}">${D.sign(d)}</text></g>`}));b+='</g>'});
  $('#gn',el).innerHTML=D.svg(W,H,b);$$('.row',el).forEach(r=>{r.onmousemove=e=>{const[a,v,w]=r.dataset.t.split('|');D.tip(`${a}<br>${v} Mbit/s<br><span class="m">Track higher in ${w} of 10 pairs</span>`,e)};r.onmouseleave=()=>D.tip()});
  const cnt=m=>G.flatMap(g=>RA.map(([r])=>get(g,r,m))),sm=m=>{const a=cnt(m);return{p:a.filter(x=>x[0]>0).length,u:a.filter(x=>x[1]>0).length,d:a.filter(x=>x[2]<0).length}},e=sm('t100'),w=sm('whole_t100'),n=D.PN[s.ref];s.tally=[e,w];
  $('#gnh',el).textContent=s.n<1?`During the fault: Track ahead of ${n} in ${NUM[e.p]} of ten`:`Fault: ${NUM[e.p]} of ten. Full run: ${NUM[w.p]} of ten.`;
  const q=s.n<1?e:w,z=10-q.u-q.d;$('#gnt',el).innerHTML=`<b style="color:${C.ok}">●</b> clearly above zero: ${q.u}. <b style="color:${C.mut}">○</b> includes zero: ${z}. <b style="color:${C.late}">◆</b> clearly below: ${q.d}. `+({d100:s.n<1?'With Minstrel the radio already adapts, so less is left to gain.':'A positive mean is not the same as an interval above zero.',simple:'With MCS 5, Simple beats Track during the fault in G7, G9 and G10.',hard:'Hard is slightly ahead during the G11 fault with MCS 5. With Minstrel, its deep cut costs more.'})[s.ref]}});

/* finding B -------------------------------------------------------- */
const cumul=(sc,ra)=>{const c=[0];for(let w=0;w<16;w++){let v=0;for(const a in W8)for(let i=62001;i<=62010;i++){const r=p=>ST.runs[[sc,ra,a,p,i].join('|')].t[w];v+=W8[a]/10*6*(r('track')-r('d100'))}c.push(c[w]+v)}return c};
D.ledger=(sc,ra)=>{const e=36*ST.contrasts[[sc,ra,'d100','t100'].join('|')][0],n=96*ST.contrasts[[sc,ra,'d100','whole_t100'].join('|')][0];return{e,n,o:n-e}};
D.add({id:'finding-b',title:'Finding B: the gain and what it cost',steps:3,A:{t:45},B:{t:35,steps:2},
 html:`<h1 id="ldh"></h1><div class="abs" id="ldc" style="left:96px;top:176px;display:flex;gap:34px"></div><div class="abs" id="ld" style="left:96px;top:262px"></div>
 <div class="abs" style="left:1330px;top:262px;width:494px"><p class="lead">Won during the fault</p><p id="ld1" class="ldn"></p><div data-s="1"><p class="lead" style="margin-top:16px">Lost or won outside it</p><p id="ld2" class="ldn"></p></div><div data-s="2"><p class="lead" style="margin-top:16px;border-top:4px solid var(--dim);padding-top:18px">Net over the run, Mbit</p><p id="ld3" class="ldn" style="font-size:138px"></p></div></div>
 <p class="abs lead" data-s="2" style="left:96px;top:884px;width:1728px;font-size:31px" id="ldn"></p>`,
 src:[['derived','Track minus D100, ten paired runs, weights 50/25/25. Curve: whole 6 s cycles. Numbers: packets by send time.']],
 init(el,s){s.sc='G7';s.ra='fixed';s.x=0;s.n=0;const c=$('#ldc',el);s.set=D.seg(c,'',G.map(g=>[g,g]),'G7',v=>{s.sc=v;s.x=0;s.plot()});s.set2=D.seg(c,'',RA,'fixed',v=>{s.ra=v;s.x=0;s.plot()});s.plot()},
 enter(){this.x=0;this.plot()},restart(){this.x=this.n===1||this.n===2?60:0;this.plot()},reset(){this.x=0;this.set2('fixed');this.set('G7')},skip(){this.x=this.lim();this.head()},snap(){this.x=96;this.n=2;this.plot()},lim(){return this.n>=1?96:60},
 step(n){this.n=n;const g=n>=3?'G10':'G7';if(!ov()&&this.sc!==g){this.x=0;this.sc=g;this.set(g,false)}if(n<1&&this.x>60)this.x=60;this.plot()},
 plot(){const s=this,el=s.el,c=s.c=cumul(s.sc,s.ra),L=D.ledger(s.sc,s.ra),W=1190,H=600,x0=96,w=W-x0-60,y0=54,h=H-y0-88;
  let lo=Math.min(0,...c),hi=Math.max(0,...c);const st=hi-lo>150?50:hi-lo>60?25:10;lo=Math.floor(lo/st-.1)*st;hi=Math.ceil(hi/st+.1)*st;
  const X=s.X=t=>x0+t/96*w,Y=s.Y=v=>y0+h-(v-lo)/(hi-lo)*h;let b=`<rect x="${X(18.5)}" y="${y0}" width="${X(60)-X(18.5)}" height="${h}" fill="#131d31"/><rect x="${X(24)}" y="${y0}" width="${X(54.5)-X(24)}" height="${h}" fill="#1a2740"/><text x="${X(39.25)}" y="${y0-14}" text-anchor="middle">fault, start differs by run</text>`;
  for(let v=lo;v<=hi;v+=st)b+=`<line class="${v===0?'axis':'grid'}" x1="${x0}" x2="${x0+w}" y1="${Y(v)}" y2="${Y(v)}"/><text class="num" x="${x0-14}" y="${Y(v)+9}" text-anchor="end">${v<0?'−'+-v:v}</text>`;
  for(const t of[0,24,48,72,96])b+=`<text class="num" x="${X(t)}" y="${y0+h+38}" text-anchor="middle">${t}</text>`;b+=`<text x="${x0+w/2}" y="${H-8}" text-anchor="middle">time, s</text><text class="ink b" x="0" y="24">Track ahead, Mbit</text>`;
  b+=`<path id="lda" fill="${C.ok}" opacity=".22"/><path id="ldb" fill="${C.late}" opacity=".24"/><polyline id="ldl" fill="none" stroke="${C.ink}" stroke-width="7" stroke-linejoin="round"/><circle id="ldp" r="13" fill="${C.ink}" stroke="${C.bg}" stroke-width="3"/><text id="ldv" class="num ink b" style="font-size:40px"></text>`;$('#ld',el).innerHTML=D.svg(W,H,b);
  const put=(q,v)=>{const e=$(q,el);e.textContent=D.sign(v,1);e.style.color=v<0?C.late:C.ok};put('#ld1',L.e);put('#ld2',L.o);put('#ld3',L.n);const r=n=>Math.abs(n).toFixed(0);
  $('#ldh',el).textContent=s.n<1?`During the fault, Track delivers ${r(L.e)} Mbit more on time`:s.n<2&&L.o<0?`Then the climb back costs ${r(L.o)} Mbit`:L.n<0?`Ahead during the fault, behind at the end`:`In ${s.sc}, the gain ${L.o<0?'survives the recovery':'has no recovery cost'}`;
  const a=ST.contrasts[[s.sc,s.ra,'d100','t100'].join('|')][0],z=ST.contrasts[[s.sc,s.ra,'d100','whole_t100'].join('|')][0];
  $('#ldn',el).innerHTML=`As rates: <b>${D.sign(a)}</b> Mbit/s over 36 s, <b>${D.sign(z)}</b> Mbit/s over 96 s. The periods differ, so compare the Mbit. `+(s.ra==='fixed'&&s.sc!=='G11'?(s.sc==='G10'?'Here the gain during the fault is larger than the cost of the climb back.':'From 25, Track needs five clean cycles to reach 50 again, even on a healthy path.'):'');s.head()},
 head(){const s=this,x=s.x,c=s.c,X=s.X,Y=s.Y,P=[];for(let i=0;i<=16&&i*6<=x+1e-6;i++)P.push([i*6,c[i]]);const i=Math.floor(x/6);if(x<96&&x>i*6)P.push([x,c[i]+(c[i+1]-c[i])*(x/6-i)]);
  const at=(t,v)=>X(t).toFixed(1)+' '+Y(v).toFixed(1);$('#ldl',s.el).setAttribute('points',P.map(p=>at(...p).replace(' ',',')).join(' '));
  const area=f=>{let d='M'+at(0,0);for(let j=0;j<P.length;j++){if(j){const[a,b]=[P[j-1],P[j]];if(a[1]*b[1]<0){const k=a[1]/(a[1]-b[1]);d+='L'+at(a[0]+(b[0]-a[0])*k,0)}}d+='L'+at(P[j][0],f(P[j][1]))}return d+'L'+at(P[P.length-1][0],0)+'Z'};
  $('#lda',s.el).setAttribute('d',area(v=>Math.max(0,v)));$('#ldb',s.el).setAttribute('d',area(v=>Math.min(0,v)));const e=P[P.length-1],p=$('#ldp',s.el);p.setAttribute('cx',X(e[0]));p.setAttribute('cy',Y(e[1]));const v=$('#ldv',s.el);v.textContent=D.sign(e[1],0);v.setAttribute('x',X(e[0])+(e[0]>86?-20:20));v.setAttribute('text-anchor',e[0]>86?'end':'start');v.setAttribute('y',Y(e[1])-22)},
 frame(t,dt){const to=this.lim();if(this.x>=to)return;this.x=D.reduced?to:Math.min(to,this.x+dt*17);this.head()}});

/* limits ----------------------------------------------------------- */
D.add({id:'limits',title:'What these results do not show',steps:0,A:{t:25},
 html:`<h1>What these results do not show</h1><div class="abs" style="left:96px;top:186px;width:1728px">${[
 ['Simulation only','No hardware was tested. Five designed rooms do not represent all buildings.'],
 ['Better than existing protocols','GCC, SCReAM and BBR were not run. I make no claim against them.'],
 ['Why Track loses at the end','Track and D100 differ in two ways: how long they cut, and how they return.'],
 ['Statistical certainty','Ten paired runs per result. The intervals describe these runs.'],
 ['Moving people or rooms','One link changes once. The channel is fixed before and after.']].map(([a,b])=>`<div style="display:grid;grid-template-columns:620px 1fr;gap:40px;padding:29px 0;border-top:1.5px solid var(--line);align-items:baseline"><p style="font:700 43px/1.15 var(--disp)">${a}</p><p class="lead">${b}</p></div>`).join('')}</div>`});

/* conclusion ------------------------------------------------------- */
D.add(D.gl({id:'conclusion',thumb:2,title:'Conclusion and questions',steps:3,A:{t:20},B:{t:15},
 html:`<div class="abs view" id="endv" style="inset:0;opacity:0;transition:opacity .8s"></div><div id="ends" class="abs" style="inset:0;opacity:0;transition:opacity .8s;background:linear-gradient(90deg,#0a0f1a 0,#0a0f1ae8 34%,#0a0f1a00 64%);pointer-events:none"></div>
 <div data-s="0-2" style="position:absolute;inset:0"><h1 class="abs" style="left:96px;top:60px;font:700 64px/1.1 var(--disp);letter-spacing:-.02em">Should the sender find the cause first?</h1><div class="abs" style="left:96px;top:200px;width:1728px">${[
 ['Can it name the cause?','In a known setup, yes: 60 of 60. In a new room, the same thresholds failed.',0],
 ['Does the name improve the action?','Not here. Perfect labels gave 23% less data on time than always cutting.',1],
 ['Does the gain last through recovery?','Ahead in ten of ten during the fault. Ahead in six of ten over the full run.',2]].map(([a,b,n])=>`<div data-s="${n}-2" style="padding:30px 0;border-top:1.5px solid var(--line)"><p style="font:700 54px/1.12 var(--disp)">${a}</p><p class="lead" style="font-size:38px;margin-top:10px">${b}</p></div>`).join('')}
 <p data-s="2" style="margin-top:12px;font:700 46px/1.2 var(--disp);color:var(--ok);border-top:1.5px solid var(--line);padding-top:34px">Judge a rate rule over the fault and the recovery together.</p></div></div>
 <div data-s="3" style="position:absolute;inset:0"><p class="abs" style="left:96px;top:360px;font:700 190px/1 var(--disp);letter-spacing:-.035em">Questions?</p>
 <div class="abs" style="left:96px;bottom:100px"><p style="font:600 37px/1.3 var(--disp);max-width:860px">Timely UDP Delivery and Recovery in Simulated Two-Hop Wi-Fi 6 Networks</p><p class="lead" style="margin-top:14px;font-size:31px">Omar Abdallah Mohammad Alsaeed, An-Najah National University</p></div></div>`,
 on3(q){const v=D.view;if(q&&!(v.host&&this.el.contains(v.host))){v.mount($('#endv',this.el),1920,1080,{shift:[-420,-20],controls:false,labels:false});v.traffic=true;v.other=v.ray=false;v.obs=false;v.mode='persp';v.load('G10')}$('#endv',this.el).style.opacity=$('#ends',this.el).style.opacity=q?1:0;this.q=q},
 step(n){this.on3(n>=3&&!ov())},snap(){},frame(t,dt){if(this.q)D.view.frame(dt)},skip(){D.view.skip()}}));
})();
