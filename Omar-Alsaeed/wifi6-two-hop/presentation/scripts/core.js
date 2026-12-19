/* Deck engine. One stage of 1920x1080 units scaled to the window, one animation loop for the visible slide only.
   Classic scripts, no modules, no fetch: index.html works when opened directly from disk.
   Two routes (A: full version, B: short version) select slides from one list. */
(function(){
'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const D=window.Deck={slides:[],cur:null,step:0,route:'A',scale:1,paused:false,reduced:false,low:false,started:false,t0:null,canvases:[],errors:[],hist:[],back:null,timing:true};
const stage=()=>$('#stage');
D.$=$;D.$$=$$;
D.add=s=>D.slides.push(s);
D.order=(r=D.route)=>D.slides.filter(s=>s[r]);
D.backups=()=>D.slides.filter(s=>s.backup);
D.by=id=>D.slides.find(s=>s.id===id);
D.max=(s=D.cur)=>s[D.route]&&s[D.route].steps!==undefined?s[D.route].steps:(s.steps||0);
D.total=(r=D.route)=>D.order(r).reduce((a,s)=>a+s[r].t,0);

/* ---------- drawing helpers ---------- */
D.C={bg:'#0a0f1a',panel:'#121b2b',line:'#2b3953',ink:'#f6f2ea',mut:'#b4c0d0',dim:'#7f90a6',ok:'#56d6b4',late:'#ffb52e',lost:'#ff6464',load:'#8fb3ff',
 track:'#19b0d0',d100:'#ea7d30',hard:'#a488f2',simple:'#4bb35a',fixed:'#93a2b4'};
D.PN={track:'Track',d100:'D100',hard:'Hard',simple:'Simple',fixed:'Fixed'};
D.SN={G7:'Apartment',G8:'Open office',G9:'Corridor',G10:'Two floors',G11:'Metal hall'};
D.mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
D.canvas=(host,w,h)=>{const c=document.createElement('canvas');c.style.width=w+'px';c.style.height=h+'px';host.appendChild(c);
 const o={c,w,h,g:c.getContext('2d'),fit(){const k=Math.min(D.low?1:2,Math.max(.5,D.scale*(window.devicePixelRatio||1)));
  if(c.width!==Math.round(w*k)){c.width=Math.round(w*k);c.height=Math.round(h*k)}o.k=k;o.g.setTransform(k,0,0,k,0,0)},clear(){o.g.clearRect(0,0,w,h)}};
 D.canvases.push(o);o.fit();return o};
D.text=(g,s,x,y,{size=28,color=D.C.mut,align='left',weight=500,font='Red Hat Text',base='alphabetic'}={})=>{g.font=`${weight} ${size}px '${font}','Segoe UI',sans-serif`;g.fillStyle=color;g.textAlign=align;g.textBaseline=base;g.fillText(s,x,y)};
D.svg=(w,h,body)=>`<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`;
D.ease=x=>x<0?0:x>1?1:x*x*(3-2*x);
D.lerp=(a,b,k)=>a+(b-a)*k;
D.rng=seed=>()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
D.sign=(v,n=2)=>(v<0?'−':'+')+Math.abs(v).toFixed(n);
D.num=(v,n=2)=>(v<0?'−':'')+Math.abs(v).toFixed(n);
/* segmented buttons: returns a setter; set.enable(v,bool) greys out unsupported values */
D.seg=(host,label,items,val,cb)=>{const d=document.createElement('div');d.className='seg';d.innerHTML=(label?`<span>${label}</span>`:'')+items.map(([v,t,c])=>`<button class="btn" data-v="${v}">${c?`<i class="k" style="background:${c}"></i>`:''}${t}</button>`).join('');
 host.appendChild(d);const set=(v,fire=true)=>{$$('.btn',d).forEach(b=>{const on=b.dataset.v===String(v);b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});if(fire)cb(v)};
 set.enable=(v,ok)=>{const b=$$('.btn',d).find(b=>b.dataset.v===String(v));if(b)b.disabled=!ok};set.el=d;
 $$('.btn',d).forEach(b=>b.onclick=()=>set(b.dataset.v));set(val,false);return set};
D.btn=(host,t,cb,on=false)=>{const b=document.createElement('button');b.className='btn'+(on?' on':'');b.innerHTML=t;b.onclick=()=>cb(b);host.appendChild(b);return b};
D.tip=(html,e)=>{const t=$('#tip');if(!html){t.style.opacity=0;return}t.innerHTML=html;const r=stage().getBoundingClientRect();let x=(e.clientX-r.left)/D.scale+20,y=(e.clientY-r.top)/D.scale+20;
 if(x+t.offsetWidth>1900)x-=t.offsetWidth+40;if(y+t.offsetHeight>1060)y-=t.offsetHeight+40;t.style.left=x+'px';t.style.top=y+'px';t.style.opacity=1};
let toastT;D.toast=m=>{const t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(toastT);toastT=setTimeout(()=>t.classList.remove('on'),3200)};

/* ---------- build ---------- */
function guard(s,f){try{return f()}catch(e){D.errors.push(s.id+': '+e.message);console.error(s.id,e)}}
function ensure(s){if(s.ready)return;s.ready=true;guard(s,()=>s.init&&s.init(s.el,s))}
D.ensure=ensure;
D.build=()=>{
 /* a talk needs its motion, so it starts on. The start screen says so when the system asks for less. */
 D.sysReduced=matchMedia('(prefers-reduced-motion: reduce)').matches;D.reduced=/[?&]calm/.test(location.search);document.body.classList.toggle('reduced',D.reduced);
 let bn=0;
 D.slides.forEach(s=>{const e=document.createElement('section');e.className='slide'+(s.cls?' '+s.cls:'');e.id=s.id;e.setAttribute('aria-label',s.title);if(s.backup)s.bn=++bn;
  const K={recorded:'Recorded runs',derived:'Derived statistic',concept:'Illustration'};
  e.innerHTML=s.html+(s.src?`<div class="src">${s.src.map(([k,t])=>`<i class="${k}"></i><span><b>${K[k]}.</b> ${t}</span>`).join('')}</div>`:'')+(s.plain?'':'<div class="no"></div>');
  stage().insertBefore(e,$('#prog'));s.el=e;e.addEventListener('click',ev=>{if(document.body.classList.contains('overview')){ev.stopPropagation();D.overview(false);D.go(s,0,true)}},true);
  const c=document.createElement('div');c.className='cap';stage().appendChild(c);s.cap=c});
 number();fit();addEventListener('resize',fit);
 const h=/^#([a-z0-9-]+)(?:\.(\d+))?$/.exec(location.hash),t=h&&D.by(h[1]);
 D.go(t||D.slides[0],t&&h[2]?+h[2]:0);
 if(t)D.begin(D.route);else startScreen();
 requestAnimationFrame(loop);
 setTimeout(()=>{D.slides.filter(s=>s.snap).forEach(s=>{ensure(s);guard(s,()=>s.snap())});if(D.cur.enter)guard(D.cur,()=>D.cur.enter());applyStep(D.cur,D.step);D.snapped=true},60)};
function number(){const o=D.order();D.slides.forEach(s=>{const i=o.indexOf(s);s.label=s.backup?'B'+s.bn:i>=0?String(i+1):'';const n=$('.no',s.el);if(n)n.textContent=s.backup?'Backup '+s.bn:i>=0?`${i+1} / ${o.length}`:'';s.cap.textContent=(s.label?s.label+'  ':'')+s.title})}
function fit(){const W=innerWidth,H=innerHeight,k=D.scale=Math.min(W/1920,H/1080);stage().style.transform=`translate(${-960*k}px,${-540*k}px) scale(${k})`;
 D.canvases.forEach(c=>c.fit());const s=D.cur;if(s&&s.ready){if(s.resize)guard(s,()=>s.resize());if(s.draw)guard(s,()=>s.draw())}}
D.refit=fit;

/* ---------- routes and start ---------- */
const mmss=s=>{const n=s<0;s=Math.abs(Math.round(s));return(n?'−':'')+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')};
D.mmss=mmss;
function startScreen(){const e=$('#start');e.innerHTML=`<div class="sbox"><p class="st">Choose a route</p>
 <button class="rt" data-r="A"><b>Full version</b><span>${D.order('A').length} slides, ${mmss(D.total('A'))}</span></button>
 <button class="rt" data-r="B"><b>Short version</b><span>${D.order('B').length} slides, ${mmss(D.total('B'))}</span></button>
 <div class="sopt"><button data-o="pres">Open presenter window</button><button data-o="low">Light graphics</button><button data-o="motion">Less motion</button></div>
 <p class="sh">Space starts the full version. Press 2 for the short version. A switches route later, K opens the backup slides, ? lists all keys.</p>${D.sysReduced?'<p class="sh" style="color:var(--late);margin-top:10px">Animations are turned off in this computer’s settings. They are on in this talk. Choose Less motion to turn them off here too.</p>':''}</div>`;
 $$('.rt',e).forEach(b=>b.onclick=()=>D.begin(b.dataset.r));
 const o=n=>$(`[data-o="${n}"]`,e);o('pres').onclick=()=>D.presenter();o('low').onclick=()=>{D.setLow(!D.low);o('low').classList.toggle('on',D.low)};o('motion').onclick=()=>{D.motion();o('motion').classList.toggle('on',D.reduced)};
 o('motion').classList.toggle('on',D.reduced);e.classList.add('on')}
D.begin=r=>{D.started=true;$('#start').classList.remove('on');D.route=r;number();D.t0=Date.now();D.hist=[];prog();sync();clock()};
D.setRoute=r=>{const was=D.cur;D.route=r;number();if(!was.backup&&!was[r]){const i=D.slides.indexOf(was);let j=i;while(j>0&&!D.slides[j][r])j--;D.go(D.slides[j],0)}else D.go(was,Math.min(D.step,D.max(was)));
 D.toast(r==='A'?`Full version: ${D.order().length} slides, ${mmss(D.total())}`:`Short version: ${D.order().length} slides, ${mmss(D.total())}`)};

/* ---------- navigation ---------- */
function applyStep(s,n){$$('[data-s]',s.el).forEach(e=>{const[a,b]=e.dataset.s.split('-').map(Number);e.classList.toggle('show',n>=a&&(isNaN(b)||n<=b))});if(s.step)guard(s,()=>s.step(n))}
function prog(){const s=D.cur,o=D.order(),i=o.indexOf(s);if(i<0)return;const m=D.max(s);$('#prog div').style.transform=`scaleX(${o.length<2?1:Math.min(1,(i+(m?D.step/(m+1):0))/(o.length-1))})`}
let trT;
D.go=(s,st=0,jump=false)=>{if(typeof s==='string')s=D.by(s);if(!s)return;const old=D.cur;
 if(jump&&old){D.hist.push([old.id,D.step]);if(D.hist.length>40)D.hist.shift()}
 if(s.backup&&old&&!old.backup)D.back=[old.id,D.step];
 if(old&&old!==s){const fwd=D.slides.indexOf(s)>D.slides.indexOf(old);$$('.slide.out').forEach(e=>e.classList.remove('out'));clearTimeout(trT);old.el.classList.remove('on');if(old.leave)guard(old,()=>old.leave());
  if(!D.reduced){stage().dataset.dir=s.cutin?'cut':fwd?'f':'b';old.el.classList.add('out');trT=setTimeout(()=>old.el.classList.remove('out'),520)}}
 D.tip();ensure(s);D.cur=s;D.step=Math.max(0,Math.min(D.max(s),st));s.el.classList.add('on');s.time=0;D.canvases.forEach(c=>{if(s.el.contains(c.c))c.fit()});
 if(s.enter)guard(s,()=>s.enter());applyStep(s,D.step);prog();
 try{history.replaceState(null,'','#'+s.id)}catch(e){}
 setTimeout(()=>{const o=D.order(),nx=o[o.indexOf(s)+1];if(nx&&D.cur===s)ensure(nx)},700);sync()};
const stepTo=n=>{D.step=n;applyStep(D.cur,n);prog();sync()};
D.next=()=>{if(!D.started)return D.begin('A');const s=D.cur;if(D.step<D.max(s))return stepTo(D.step+1);if(s.backup)return D.ret();const o=D.order(),i=o.indexOf(s);if(i<0)return D.go(o[0]);if(i<o.length-1)D.go(o[i+1])};
D.prev=()=>{const s=D.cur;if(D.step>0)return stepTo(D.step-1);if(s.backup)return D.ret();const o=D.order(),i=o.indexOf(s);if(i>0)D.go(o[i-1],D.max(o[i-1]))};
D.ret=()=>{const b=D.back;D.back=null;if(b)D.go(b[0],b[1]);else D.go(D.order()[0])};
D.undo=()=>{const h=D.hist.pop();if(h)D.go(h[0],h[1]);else D.toast('Nothing to undo')};
D.restart=()=>{const s=D.cur;s.time=0;D.pause(false);if(s.restart)guard(s,()=>s.restart());D.step=Math.min(D.step,D.max(s));applyStep(s,D.step);sync()};
D.reset=()=>{const s=D.cur;s.time=0;D.pause(false);if(s.reset)guard(s,()=>s.reset());else if(s.restart)guard(s,()=>s.restart());stepTo(0)};
D.skip=()=>{const s=D.cur;if(s.skip)guard(s,()=>s.skip());else s.time=999;if(s.frame)guard(s,()=>s.frame(s.time,0))};
D.pause=v=>{D.paused=v===undefined?!D.paused:v;$('#b-pause').textContent=D.paused?'Resume':'Pause';$('#b-pause').classList.toggle('on',D.paused);sync()};
D.motion=()=>{D.reduced=!D.reduced;document.body.classList.toggle('reduced',D.reduced);$('#b-motion').classList.toggle('on',D.reduced);const s=D.cur;s.time=0;if(s.restart)guard(s,()=>s.restart());applyStep(s,D.step);D.toast(D.reduced?'Reduced motion on':'Reduced motion off')};
D.setLow=(v,auto)=>{D.low=v;$('#b-low').classList.toggle('on',v);if(D.view)D.view.quality();fit();D.toast(auto?'Switched to light graphics for this computer':v?'Light graphics on':'Full graphics on')};
D.full=()=>{if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen().catch(()=>{})};
D.overview=v=>{const b=document.body,on=v===undefined?!b.classList.contains('overview'):v;if(on&&!D.started)return;b.classList.toggle('overview',on);
 const L=[...D.order(),...D.backups()],cols=8,w=212,gap=18,k=w/1920,h=1080*k,row=h+40;
 D.slides.forEach(s=>{s.el.style.transform='';s.el.classList.remove('cur','in');s.cap.classList.remove('in')});
 if(on)L.forEach((s,i)=>{ensure(s);const st=s.thumb===undefined?D.max(s):s.thumb;$$('[data-s]',s.el).forEach(e=>{const[a,b]=e.dataset.s.split('-').map(Number);e.classList.toggle('show',st>=a&&(isNaN(b)||st<=b))});if(s.draw)guard(s,()=>s.draw());const bk=s.backup?1:0,n=bk?i-D.order().length:i,c=n%cols,r=Math.floor(n/cols)+(bk?Math.ceil(D.order().length/cols):0),x=52+c*(w+gap),y=40+r*row+(bk?34:0);
  s.el.style.transform=`translate(${x}px,${y}px) scale(${k})`;s.el.classList.add('in');s.cap.classList.add('in');s.cap.style.left=x+'px';s.cap.style.top=y+h+7+'px';s.el.classList.toggle('cur',s===D.cur)});
 else if(D.cur.enter)guard(D.cur,()=>{D.cur.enter();applyStep(D.cur,D.step)})};
/* backup menu: letters open a slide directly */
D.menu=v=>{const m=$('#menu'),on=v===undefined?!m.classList.contains('on'):v;m.classList.toggle('on',on);if(!on)return;
 m.innerHTML=`<div><p class="st">Backup slides</p><div class="mg">${D.backups().map((s,i)=>`<button data-i="${s.id}"><kbd>${String.fromCharCode(97+i)}</kbd>${s.title}</button>`).join('')}</div><p class="sh">Press a letter. Next or Back returns to the slide you left. Esc closes.</p></div>`;$$('button',m).forEach(b=>b.onclick=()=>{D.menu(false);D.go(b.dataset.i,0)})};

/* ---------- loop ---------- */
let last=0,frames=0,ft=0,slow=0;D.fps=0;
function loop(t){requestAnimationFrame(loop);if(D.low&&t-last<30)return;const dt=Math.min(.05,(t-last)/1000);last=t;frames++;
 if(t-ft>1000){D.fps=Math.round(frames*1000/(t-ft));frames=0;ft=t;if(D.snapped&&D.cur.gl&&!document.hidden&&document.hasFocus()&&!D.low&&D.fps<22){if(++slow>=4)D.setLow(true,true)}else slow=0}
 if(document.hidden||document.body.classList.contains('overview')||$('#black').classList.contains('on'))return;
 const s=D.cur;if(s.frame&&(!D.paused||s.always)){if(!D.paused)s.time+=dt;try{s.frame(s.time,D.paused?0:dt)}catch(e){if(!s.bad){s.bad=1;D.errors.push(s.id+' frame: '+e.message);console.error(s.id,e)}}}}
/* time plan: where the talk should be when the current slide starts */
D.plan=()=>{const o=D.order(),i=o.indexOf(D.cur.backup&&D.back?D.by(D.back[0]):D.cur);return i<0?0:o.slice(0,i).reduce((a,s)=>a+s[D.route].t,0)};
D.elapsed=()=>D.t0?(Date.now()-D.t0)/1000:0;
function clock(){const e=D.elapsed(),T=D.total(),c=$('#clock');c.textContent=mmss(e)+' / '+mmss(T);c.classList.toggle('over',e>T);presTick(e,T)}
setInterval(()=>clock(),500);

/* ---------- notes ---------- */
const esc=s=>String(s);
function scriptHTML(s){const n=(window.NOTES||{})[s.id];if(!n)return'';const L=s.backup?n.A:(n[D.route]||n.A);
 return L.map((p,i)=>`<p class="say${i===D.step?' now':''}${i<D.step?' done':''}"><b>${i+1}</b>${esc(p)}</p>`).join('')}
D.notesHTML=()=>'<p dir="ltr">This copy has no speaker notes.</p>';
D.notes=v=>{const e=$('#notes'),on=v===undefined?!e.classList.contains('on'):v;e.classList.toggle('on',on);sync()};

/* ---------- presenter window ---------- */
let pw=null,pk='';
D.pw=()=>pw;
D.presenter=()=>{if(pw&&!pw.closed){pw.focus();return true}pw=window.open('','deck-presenter','width=1360,height=800');
 if(!pw){D.toast('The presenter window was blocked. Allow pop-ups for this page, then press S.');return false}
 const u=p=>new URL(p,document.baseURI).href;
 pw.document.open();pw.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>Presenter view (private)</title><link rel="stylesheet" href="${u('styles/fonts.css')}"><link rel="stylesheet" href="${u('styles/deck.css')}"><link rel="stylesheet" href="${u('styles/presenter.css')}"></head><body class="pv reduced">
 <header><div class="tm"><b id="t">0:00</b><span>elapsed</span></div><div class="tm"><b id="rm">0:00</b><span>remaining</span></div><div class="tm"><b id="pc">0:00</b><span id="pcl">on time</span></div><div class="tm"><b id="sl"></b><span id="st"></span></div><div class="tm"><b id="ck"></b><span>clock</span></div><div id="pb"><i></i><u></u></div></header>
 <main><section class="lf"><div class="pz" id="cz"><div class="pstage"></div></div><p class="cp" id="cn"></p><div class="pz sm" id="nz"><div class="pstage"></div></div><p class="cp" id="nn"></p></section><section class="rt" id="n" dir="rtl"></section></main>
 <footer><button data-a="prev">Back</button><button data-a="next" class="pri">Next</button><button data-a="restart">Replay</button><button data-a="skip">Skip animation</button><button data-a="pause">Pause</button><button data-a="black">Black screen</button><button data-a="reset">Reset slide</button><button data-a="ret">Return to talk</button><button data-a="undo">Undo jump</button><button data-a="route">Switch route</button><button data-a="timer">Reset timer</button><button data-a="enonly">English</button><select id="jump"></select></footer></body></html>`);pw.document.close();
 const d=pw.document,act={prev:D.prev,next:D.next,restart:D.restart,skip:D.skip,pause:()=>D.pause(),black:()=>$('#black').classList.toggle('on'),reset:D.reset,ret:()=>D.cur.backup?D.ret():D.toast('Already in the main talk'),undo:D.undo,route:()=>D.setRoute(D.route==='A'?'B':'A'),timer:()=>{D.t0=Date.now();clock()},enonly:()=>d.body.classList.toggle('eng')};
 d.querySelectorAll('footer button').forEach(b=>b.onclick=()=>{act[b.dataset.a]();b.blur()});
 const j=d.getElementById('jump');j.onchange=()=>{if(j.value)D.go(j.value,0,true);j.blur()};d.addEventListener('keydown',key);pk='';sync();clock();return true};
function cloneTo(s,host,step){const e=s.el.cloneNode(true),A=[...s.el.querySelectorAll('canvas')],B=[...e.querySelectorAll('canvas')];e.removeAttribute('id');e.className='slide on '+(s.cls||'');e.style.transform='';
 if(step!==undefined)e.querySelectorAll('[data-s]').forEach(x=>{const[a,b]=x.dataset.s.split('-').map(Number);x.classList.toggle('show',step>=a&&(isNaN(b)||step<=b))});
 const n=host.ownerDocument.importNode(e,true),cs=[...n.querySelectorAll('canvas')];cs.forEach((c,i)=>{c.width=Math.max(1,Math.round(A[i].width/2));c.height=Math.max(1,Math.round(A[i].height/2))});host.replaceChildren(n);host._p=cs.map((c,i)=>[A[i],c]);paint(host)}
function paint(host){for(const[a,b]of host._p||[])if(a.width&&a.height)try{b.getContext('2d').drawImage(a,0,0,b.width,b.height)}catch(e){}}
function presTick(e,T){if(!pw||pw.closed||!pw.document.getElementById('t'))return;const d=pw.document,g=i=>d.getElementById(i);g('t').textContent=mmss(e);g('rm').textContent=mmss(T-e);g('rm').className=e>T?'over':'';
 const s=D.cur,p=D.plan(),own=s[D.route]?s[D.route].t:0,late=e-(p+own),early=p-e;g('pc').textContent=late>0?'+'+mmss(late):early>5?mmss(early):'0:00';g('pc').className=late>10?'over':'';g('pcl').textContent=late>0?'behind plan':early>5?'ahead of plan':'on plan';
 g('ck').textContent=new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});const pb=g('pb');pb.firstElementChild.style.width=Math.min(100,e/T*100)+'%';pb.lastElementChild.style.left=Math.min(100,(p+own)/T*100)+'%';
 const cz=d.querySelector('#cz .pstage');if(cz&&D.cur.frame&&!D.paused)paint(cz)}
function sync(){const s=D.cur;if(!s)return;if($('#notes').classList.contains('on'))$('#notes').innerHTML=D.notesHTML(s);
 if(!pw||pw.closed||!pw.document.getElementById('n'))return;const d=pw.document,o=D.order(),i=o.indexOf(s),nx=s.backup?D.by(D.back?D.back[0]:o[0].id):o[i+1],m=D.max(s);
 d.getElementById('sl').textContent=s.backup?'Backup '+s.bn:`${i+1} / ${o.length}`;d.getElementById('st').textContent=`step ${D.step} of ${m}, plan ${s[D.route]?mmss(s[D.route].t):'none'}`;
 d.getElementById('n').innerHTML=D.notesHTML(s);const now=d.querySelector('.say.now');if(now)now.scrollIntoView({block:'nearest'});
 d.getElementById('cn').textContent=s.title+(D.paused?' (paused)':'');d.getElementById('nn').textContent=D.step<m?`Next click: step ${D.step+1} here. Then: ${nx?nx.title:'end'}`:nx?(s.backup?'Next click returns to: ':'Next click: ')+nx.title:'End of the talk';
 const j=d.getElementById('jump');j.innerHTML='<option value="">Jump to a slide</option>'+[...o,...D.backups()].map(x=>`<option value="${x.id}">${x.label} ${x.title}</option>`).join('');
 const k=s.id+'.'+D.step;if(k!==pk){pk=k;setTimeout(()=>{if(pw.closed||D.cur!==s)return;cloneTo(s,d.querySelector('#cz .pstage'));if(nx){ensure(nx);if(nx.draw&&!nx.gl&&nx!==s)guard(nx,()=>nx.draw());cloneTo(nx,d.querySelector('#nz .pstage'),0)}else d.querySelector('#nz .pstage').replaceChildren()},450)}}

/* ---------- input ---------- */
let digits='';
function key(e){if(e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key,tg=e.target&&e.target.tagName;if((tg==='INPUT'||tg==='SELECT')&&!['PageUp','PageDown','Escape'].includes(k))return;
 const go=f=>{e.preventDefault();f()},b=document.body,bl=$('#black').classList;
 if(bl.contains('on')){bl.remove('on');return e.preventDefault()}
 if($('#menu').classList.contains('on')){if(/^[a-z]$/.test(k)){const s=D.backups()[k.charCodeAt(0)-97];if(s)return go(()=>{D.menu(false);D.go(s,0)})}if(k==='Escape'||k==='K')return go(()=>D.menu(false))}
 if($('#help').classList.contains('on')&&k!=='F5'){$('#help').classList.remove('on');if(k==='Escape'||k==='?')return e.preventDefault()}
 if(!D.started){if(k==='1')return go(()=>D.begin('A'));if(k==='2')return go(()=>D.begin('B'))}
 if(/^\d$/.test(k)){digits+=k;return}
 if(k==='Enter'&&digits){const n=+digits;digits='';return go(()=>{D.overview(false);const o=D.order();if(o[n-1])D.go(o[n-1],0,true)})}digits='';
 if(b.classList.contains('overview')&&['ArrowRight','ArrowDown','PageDown',' ','ArrowLeft','ArrowUp','PageUp','Enter','Escape'].includes(k))return go(()=>D.overview(false));
 switch(k){case'ArrowRight':case'ArrowDown':case'PageDown':case' ':case'Enter':if(k==='Enter'&&tg==='BUTTON')return;return go(D.next);
 case'ArrowLeft':case'ArrowUp':case'PageUp':return go(D.prev);case'Home':return go(()=>D.go(D.order()[0],0,true));case'End':return go(()=>{const o=D.order();D.go(o[o.length-1],0,true)});
 case'Backspace':return go(()=>D.cur.backup?D.ret():D.undo());case'Escape':return D.cur.backup?go(D.ret):undefined;case'N':return go(()=>D.notes())}
 switch(k.toLowerCase()){case'f':return go(D.full);case'r':return go(D.restart);case'x':return go(D.skip);case'z':return go(D.reset);case'p':return go(()=>D.pause());case'o':return go(()=>D.overview());case's':return go(D.presenter);case'k':return go(()=>D.menu());case'u':return go(D.undo);
 case'a':return go(()=>D.setRoute(D.route==='A'?'B':'A'));case't':return go(()=>$('#clock').classList.toggle('on'));case'm':return go(D.motion);case'l':return go(()=>D.setLow(!D.low));case'b':case'.':return go(()=>bl.add('on'));case'?':case'h':return go(()=>$('#help').classList.toggle('on'));
 case'n':return go(()=>D.toast('Notes stay private. Press Shift+N to show them on this screen.'))}}
D.start=()=>{addEventListener('keydown',key);
 document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('button');if(b&&e.detail>0)b.blur()});
 let hide;const show=ms=>{$('#bar').classList.add('show');clearTimeout(hide);hide=setTimeout(()=>$('#bar').classList.remove('show'),ms)};
 addEventListener('mousemove',e=>{if(e.clientY>innerHeight-60&&D.started)show(2600)});
 let tx=null,ty;addEventListener('touchstart',e=>{if(e.touches.length===1&&!e.target.closest('.view,button,input')){tx=e.touches[0].clientX;ty=e.touches[0].clientY}else tx=null;if(D.started)show(3200)},{passive:true});
 addEventListener('touchend',e=>{if(tx===null)return;const dx=e.changedTouches[0].clientX-tx,dy=e.changedTouches[0].clientY-ty;if(Math.abs(dx)>50&&Math.abs(dx)>2*Math.abs(dy))(dx<0?D.next:D.prev)();tx=null},{passive:true});
 const on=(id,f)=>$(id).onclick=f;on('#b-prev',D.prev);on('#b-next',D.next);on('#b-restart',D.restart);on('#b-skip',D.skip);on('#b-pause',()=>D.pause());on('#b-over',()=>D.overview());on('#b-menu',()=>D.menu());on('#b-pres',D.presenter);on('#b-full',D.full);on('#b-help',()=>$('#help').classList.toggle('on'));on('#b-motion',D.motion);on('#b-low',()=>D.setLow(!D.low));
 $('#help').onclick=()=>$('#help').classList.remove('on');$('#black').onclick=()=>$('#black').classList.remove('on');$('#menu').onclick=e=>{if(e.target.id==='menu')D.menu(false)};
 const run=()=>D.build();(document.fonts&&document.fonts.load?Promise.race([Promise.all(["700 60px 'Red Hat Display'","500 24px 'Red Hat Text'","500 24px 'Red Hat Mono'"].map(f=>document.fonts.load(f))),new Promise(r=>setTimeout(r,1500))]).then(run,run):run())};
})();
