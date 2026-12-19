(function(){
'use strict';
const D=window.Deck,C=D.C,ST=window.STUDY,SC=window.SCENES,$=D.$,$$=D.$$,G=D.G,RA=D.RA,W8=D.W8,ORD=['fixed','d100','track','hard','simple'];
const run=(sc,ra,arm,po,id)=>ST.runs[[sc,ra,arm,po,id].join('|')];
const rows=(R,w='520px',s='')=>R.map(([a,b,c])=>`<div style="display:grid;grid-template-columns:${w} 1fr;gap:40px;padding:17px 0;border-top:1.5px solid var(--line);align-items:baseline;${s}"><p style="font:700 34px/1.2 var(--disp);${c?'color:'+c:''}">${a}</p><p style="font-size:30px;line-height:1.35;color:var(--mut)">${b}</p></div>`).join('');
const B=(id,title,h1,html,o={})=>D.add(Object.assign({id,title,backup:true,html:`<h1>${h1}</h1>${html}`},o));
const box=(h,t=176,w=1728,l=96)=>`<div class="abs" style="left:${l}px;top:${t}px;width:${w}px">${h}</div>`;
const tbl=(head,body,fs=29,W)=>`<table class="${W?'tx':''}" style="width:100%;font-size:${fs}px${W?';table-layout:fixed':''}">${W?`<colgroup>${W.map(w=>`<col style="width:${w}%">`).join('')}</colgroup>`:''}<thead><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${body.map(r=>`<tr>${r.map((c,i)=>`<td${i&&/^[−+]?[\d.]+$/.test(c)?' class="mono"':''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;

/* a */
B('b-pseudo','Track pseudocode','Track, as written in the controller',`<pre class="abs code" style="left:96px;top:170px;width:1060px">every 6 s, after the report:
  <i>if</i> cycle < 4: add round trips to the baseline; stop
  ratio = median(round trips) / median(baseline)
  <i>if</i> report or probes missing:
      first time: keep the rate
      then:       rate = min(rate, 37.5)
      stop
  <i>if</i> not active and not (ratio > 1.403 twice): stop
  active = true
  warnings = (median round trip > 100 ms)
           + (received < 95% of sent)
  <i>if</i> warnings > 0:
      rate  = min(rate, 50 - 12.5 * warnings)
      clean = 0
  <i>else</i>:
      clean = clean + 1
      <i>if</i> clean > 1: rate = min(50, rate + 6.25)
  <i>if</i> rate == 50: active = false</pre>`+box(rows([['1.403','the 95th percentile of the ratio on healthy calibration runs'],['Twice in a row','one slow cycle is not an alarm'],['min(rate, cap)','warnings never raise the rate'],['Clean twice','one quiet cycle is not a recovery'],['Not used','the relay message, and the true cause']],'250px'),190,620,1204),{src:[['concept','Shortened from the archived controller. Same order and same limits. Rates in Mbit/s.']]});

/* b */
B('b-rules','Five policies in detail','Five policies, rule by rule',box(tbl(['Policy','Reacts when','Cut','Then','Where it fits','Where it fails'],[
 ['Fixed','never','none','stays at 50','healthy path','any fault that delays data'],
 ['D100','first alarm only','12.5 per warning, for two bursts','back to 50 at once','short faults','long faults'],
 ['Track','alarm, then every cycle','cap of 37.5 or 25, by warnings','two clean cycles, then +6.25 each','long or severe faults','climb back after the fault'],
 ['Hard','alarm, then every cycle','always to 25','same as Track','mixed faults','mild faults and noise'],
 ['Simple','alarm, then every cycle','37.5 if the ratio is high, 25 if the report is short','same as Track','several MCS 5 faults','reacts to small delays']],28,[8,19,25,19,14,15]),190)+
 box(`<p class="lead">All policies send the same probes and receive the same reports. Only the decision differs. Healthy path, MCS 5, reduced bursts out of 800: D100 8, Track 11, Simple 40, Hard 54.</p>`,810),{src:[['recorded','Reduced bursts counted over all 50 healthy MCS 5 runs of each policy.']]});

/* c */
B('b-metrics','Metric definitions','What each number means',box(rows([
 ['Burst rate','What the application sends during the 4 active seconds, up to 50 Mbit/s.'],
 ['Average offered','The same data over the whole 6 s cycle: 50 × 4 / 6 = 33.33 Mbit/s.'],
 ['Goodput','Application data that reached D at any time, without headers or duplicates.'],
 ['Timely payload','Data that reached D within 100 ms of being sent. This is the main metric.',C.ok],
 ['One-way time','From the sending application to the receiving one. Simulated nodes share a clock.'],
 ['Round trip','A small probe from S to D and back. The only delay the sender can see.'],
 ['Final loss','Packets that never reached D.'],
 ['Event and whole run','Packets sent in the 36 s fault, or in all 96 s. Assigned by send time.'],
 ['Run number (ID)','The random seed and the moment of the fault. Same ID, same conditions.']],'430px'),168));

/* d */
B('b-choices','Design choices: 100 ms, UDP, 50 Mbit/s','Why these values?',box(rows([
 ['100 ms deadline','A design value for interactive data. Sprout also used 100 ms. Results for 50 and 200 ms were stored too.'],
 ['UDP','TCP would change the rate and resend by itself. With UDP, only my rule changes the rate.'],
 ['50 Mbit/s bursts','High enough to stress two hops that share a channel, and still deliverable when the path is healthy.'],
 ['4 s on, 2 s off','The same pattern as the first iperf3 version. The pause leaves time for probes and the report.'],
 ['Three learning cycles','Each room has its own normal round trip, so the limit is a ratio and not a fixed delay.'],
 ['Steps of 12.5 and 6.25','A quarter and an eighth of 50. Chosen before evaluation, not tuned on the results.'],
 ['MCS 5 and Minstrel-HT','One radio that cannot adapt, and one that can. This shows how much is left for the application.'],
 ['Two warnings','A round trip can be late without loss, and a report can be short without a late median.']],'470px'),168));

/* e */
B('b-tools','Why ns-3 and Sionna RT, and the channel','From walls to a path-loss table',box(`<p class="lead"><b>ns-3 alone</b> needs someone to say how much a wall weakens the signal. <b>Sionna RT alone</b> knows nothing about packets or queues. Each supplies what the other lacks.</p><p class="lead" style="margin-top:20px">Sionna RT 2.2.1: one million samples per source, up to six interactions, reflection and refraction, no diffraction or diffuse scattering. A second random seed changed single links by at most 0.67 dB.</p><p class="lead" style="margin-top:20px">ns-3.46.1: 802.11ax, 5.19 GHz, 40 MHz, 20 dBm, one spatial stream. The table is fixed. Only R–D and D–R change when the fault starts.</p>`,180,690)+`<div class="abs" id="bt" style="left:850px;top:170px;width:974px"></div>`,{src:[['recorded','Path loss in dB. SNR at 20 dBm in 40 MHz.']],
 init(el){$('#bt',el).innerHTML=tbl(['Scene','S–R','R–D clear','R–D blocked','SNR clear','SNR blocked'],G.map(g=>{const L=ST.links[g],S=SC[g];return[`${g} ${D.SN[g]}`,S.lossRef.SR.toFixed(1),L.RD[0].toFixed(1),L.RD_obs[0].toFixed(1),L.RD[1].toFixed(1),L.RD_obs[1].toFixed(1)]}),30)+'<p class="note" style="margin-top:26px">In G9 and G10 the obstruction also raised S–D in the ray tracer, by 23.1 and 16.8 dB. The packet simulation kept the clear value, so the two scenes may look worse than they should.</p><p class="note" style="margin-top:14px">Frequency by version: configuration C used 5.21 GHz. G3 and G7 to G11 used 5.19 GHz.</p>'}});

/* f */
B('b-repro','Reproduction commands','How another person can check this',`<pre class="abs code" style="left:96px;top:180px;width:1728px"><u># 1. Check that no archived file changed</u>
sha256sum --quiet -c SHA256SUMS

<u># 2. Recompute every table from the raw counters, and replay every decision</u>
cd code
python3 -B score.py ../evaluation
python3 -B analysis.py ../evaluation

<u># 3. Run all simulations again, about 4.8 hours with 12 workers</u>
V13_OUT=~/v13/study02 V13_WORKERS=12 bash execute.sh</pre>`+box(`<p class="lead"><b style="color:${C.ok}">Steps 1 and 2</b> were repeated on a copy of the archive while preparing this talk. The tables matched, apart from rounding below 10<sup>−13</sup>. <b style="color:${C.late}">Step 3</b> was not repeated for this talk. It needs Linux, ns-3.46.1 and the packages listed in REPRODUCE.md.</p>`,800));

/* g */
B('b-stats','Weights and paired bootstrap','Ten paired differences, resampled together',`<div class="abs" id="stc" style="left:96px;top:176px;display:flex;gap:34px"></div><div class="abs" id="sts" style="left:96px;top:270px"></div>`+box(`<p class="lead"><b>Weights.</b> Obstruction 50%, relay load 25%, other sender 25%. So half the weight is a weak link and half is competition. Set before the runs.</p><p class="lead" style="margin-top:20px"><b>Pairing.</b> One dot is one run number: Track minus D100 with the same seed and the same fault.</p><p class="lead" style="margin-top:20px"><b>Bootstrap.</b> Draw ten run numbers with replacement, take the mean, repeat 4,000 times. The middle 95% is the interval.</p><p class="lead" style="margin-top:20px"><b>Limit.</b> Ten pairs are few, and the intervals are not corrected for many comparisons.</p>`,270,594,1230),{src:[['derived','Dots: paired differences. Line: archived bootstrap interval.']],
 init(el,s){s.sc='G7';s.ra='fixed';const c=$('#stc',el);D.seg(c,'',G.map(g=>[g,g]),'G7',v=>{s.sc=v;s.plot()});D.seg(c,'',RA,'fixed',v=>{s.ra=v;s.plot()});s.plot()},
 plot(){const s=this,W=1090,H=640,x0=40,w=W-x0-40;let b='';const val=j=>[...Array(10)].map((_,i)=>Object.keys(W8).reduce((a,k)=>a+W8[k]*(run(s.sc,s.ra,k,'track',62001+i).s[j]-run(s.sc,s.ra,k,'d100',62001+i).s[j]),0)),E=val(1),F=val(6),lo=Math.floor(Math.min(-1,...E,...F)),hi=Math.ceil(Math.max(2,...E,...F)),X=v=>x0+(v-lo)/(hi-lo)*w;
  for(let v=lo;v<=hi;v++)b+=`<line class="${v?'grid':'axis'}" x1="${X(v)}" x2="${X(v)}" y1="20" y2="530"/><text class="num" x="${X(v)}" y="568" text-anchor="middle">${v<0?'−'+-v:v}</text>`;b+=`<text x="${x0+w/2}" y="616" text-anchor="middle">Track minus D100, Mbit/s on time</text>`;
  [['36 s fault',E,'t100',70],['whole 96 s run',F,'whole_t100',330]].forEach(([n,A,m,y])=>{const[d,l,h]=ST.contrasts[[s.sc,s.ra,'d100',m].join('|')];b+=`<text class="b ink" x="${x0}" y="${y-16}" style="font-size:31px">${n}</text>`;A.forEach((v,i)=>{b+=`<circle cx="${X(v)}" cy="${y+20+(i%5)*17}" r="9" fill="${v<0?C.late:C.ok}" stroke="${C.bg}" stroke-width="2"/>`});const rt=X(h)>640;b+=`<line x1="${X(l)}" x2="${X(h)}" y1="${y+130}" y2="${y+130}" stroke="${C.ink}" stroke-width="7"/><circle cx="${X(d)}" cy="${y+130}" r="11" fill="${C.ink}"/><text class="num ink" x="${X(d)}" y="${y+174}" text-anchor="${rt?'end':'start'}">${D.sign(d)} [${D.num(l)}, ${D.num(h)}]</text>`});$('#sts',s.el).innerHTML=D.svg(W,H,b)}});

/* h */
B('b-levels','Complete results, all policies','No policy is best everywhere',`<div class="abs" id="lvl" style="left:96px;top:160px"></div>`+box('<p class="note">Payload on time, Mbit/s, out of 33.33 at the full rate. The highest mean in each group is underlined.</p>',944),{src:[['derived','Means of ten run numbers, weights 50/25/25.']],
 init(el){let h=`<table class="lv" style="width:1728px;font-size:28px"><thead><tr><th></th><th></th><th colspan="5" style="text-align:center;color:var(--ink)">36 s fault</th><th colspan="5" style="text-align:center;color:var(--ink)">Whole 96 s run</th></tr><tr><th>Radio</th><th>Scene</th>${[0,1].map(()=>ORD.map(p=>`<th>${D.PN[p]}</th>`).join('')).join('')}</tr></thead><tbody>`;
  for(const[r,n]of RA)G.forEach((g,i)=>{const row=j=>{const a=ORD.map(p=>ST.levels[[g,r,p].join('|')][j]),m=Math.max(...a.map(Number));return a.map((x,k)=>`<td class="mono" style="${+x===m?`color:var(--ink);font-weight:700;box-shadow:inset 0 -5px ${C[ORD[k]]}`:'color:var(--mut)'}">${x}</td>`).join('')};h+=`<tr><td style="color:var(--ink);white-space:nowrap">${i?'':n}</td><td>${g}</td>${row(0)}${row(1)}</tr>`});$('#lvl',el).innerHTML=h+'</tbody></table>'}});

/* i */
const AM={healthy:'Healthy',wall:'Obstruction',relay:'Relay load',external:'Other sender'};
B('b-compare','All five rules on one recorded run','Any main run, any set of rules',`<div class="abs" id="cpc" style="left:96px;top:160px;width:470px;display:grid;gap:15px"></div><div class="abs" id="cp" style="left:620px;top:160px"></div><div class="abs" id="cpt" style="left:96px;top:690px;width:470px"></div>`,{steps:0,src:[['recorded','Archived 6 s records of one matched set. Table: Mbit/s on time, for this run number only.']],
 init(el,s){s.q={sc:'G7',ra:'fixed',arm:'relay',id:62001,on:['d100','track']};s.W=1204;s.H=810;const c=$('#cpc',el),up=()=>{s.plot();s.time=0};
  D.seg(c,'',G.map(x=>[x,x]),'G7',v=>{s.q.sc=v;up()});D.seg(c,'',RA,'fixed',v=>{s.q.ra=v;up()});D.seg(c,'',Object.entries(AM),'relay',v=>{s.q.arm=v;up()});
  const p=document.createElement('div');p.className='seg';c.appendChild(p);for(const k of ORD){const b=D.btn(p,'',bb=>{const i=s.q.on.indexOf(k);if(i>=0){if(s.q.on.length>1)s.q.on.splice(i,1)}else s.q.on.push(k);const on=s.q.on.includes(k);bb.classList.toggle('on',on);up()},s.q.on.includes(k));b.innerHTML=`<i class="k" style="background:${C[k]}"></i>${D.PN[k]}`}
  const r=document.createElement('div');r.className='seg';c.appendChild(r);D.btn(r,'−',()=>{s.q.id=62001+(s.q.id-62001+9)%10;up()}).setAttribute('aria-label','Previous run');const l=document.createElement('b');l.className='mono';l.style.cssText='font-size:30px;width:120px;text-align:center';r.appendChild(l);s.idl=l;D.btn(r,'+',()=>{s.q.id=62001+(s.q.id-62001+1)%10;up()}).setAttribute('aria-label','Next run');D.btn(r,'Replay',()=>{s.time=0});$$('.seg',c).forEach(e=>e.style.flexWrap='wrap');s.plot()},
 restart(){this.time=0},draw(){this.head(96)},frame(t){this.head(D.reduced?96:Math.min(96,t*16))},
 plot(){const s=this,el=s.el,q=s.q,W=s.W,x0=84,w=W-x0-8,X=v=>x0+v/96*w;s.idl.textContent=q.id;const R=['fixed','hard','simple','d100','track'].filter(k=>q.on.includes(k)).map(k=>[k,run(q.sc,q.ra,q.arm,k,q.id)]),on=R[0][1].o/1000;
  const mx=Math.max(120,...R.flatMap(([,r])=>r.rtt)),md=Math.max(8,...R.flatMap(([,r])=>r.d.map(v=>v||0))),rm=[200,300,400,600,800,1000,1500,2000,3000,5000].find(z=>z>=mx),dm=[10,20,30,40,60,100].find(z=>z>=md);
  const RW=[['Sending rate, Mbit/s','rate',34,140,50,[0,25,50]],['On time, Mbit/s','t',226,140,34,[0,15,30]],['Round trip, ms','rtt',418,140,rm,[0,rm/2,rm]],['Missing from report, %','d',610,120,dm,[0,dm/2,dm]]];
  let b='';if(q.arm!=='healthy')b+=`<rect x="${X(on)}" y="34" width="${X(on+36)-X(on)}" height="696" fill="#16213a"/><text x="${X(on+36)}" y="22" text-anchor="end">fault, 36 s</text>`;b+=`<defs><clipPath id="cpx"><rect id="cpr" x="0" y="0" width="${W}" height="${s.H}"/></clipPath></defs>`;
  for(const[n,k,y,h,m,tk]of RW){b+=`<text class="b ink" x="0" y="${y-14}" style="font-size:27px">${n}</text>`;for(const v of tk){const yy=y+h-v/m*h;b+=`<line class="grid" x1="${x0}" x2="${W-8}" y1="${yy}" y2="${yy}"/><text class="num" x="${x0-12}" y="${yy+(v===m?18:8)}" text-anchor="end" style="font-size:24px">${v}</text>`}if(k==='rtt')b+=`<line x1="${x0}" x2="${W-8}" y1="${y+h-100/m*h}" y2="${y+h-100/m*h}" stroke="${C.late}" stroke-width="2.5" stroke-dasharray="8 7"/><text x="${W-12}" y="${y+h-100/m*h-8}" text-anchor="end" style="fill:${C.late}">100 ms</text>`}
  b+='<g clip-path="url(#cpx)">';for(const[,k,y,h,m]of RW)R.forEach(([p,r],ri)=>{const Y=v=>y+h-Math.min(v,m)/m*h+(ri-(R.length-1)/2)*(k==='rate'?4:0);let d='';r[k].forEach((v,i)=>{if(v===null)return;d+=(d?'L':'M')+X(i*6).toFixed(1)+' '+Y(v).toFixed(1)+'L'+X(i*6+6).toFixed(1)+' '+Y(v).toFixed(1)});b+=`<path d="${d}" fill="none" stroke="${C[p]}" stroke-width="5" stroke-linejoin="round"/>`});
  b+='</g>';for(const t of[0,24,48,72,96])b+=`<text class="num" x="${X(t)}" y="766" text-anchor="${t===96?'end':'middle'}">${t}</text>`;b+=`<text x="${x0+w/2}" y="800" text-anchor="middle">time, s</text><line id="cph" y1="34" y2="730" stroke="${C.ink}" stroke-width="2.5"/><rect id="cpm" x="${x0}" y="34" width="${w}" height="696" fill="transparent"/>`;
  $('#cp',el).innerHTML=D.svg(W,s.H,b);const m=$('#cpm',el);m.onmousemove=e=>{const bb=m.getBoundingClientRect(),i=Math.max(0,Math.min(15,Math.floor((e.clientX-bb.left)/bb.width*16)));D.tip(`<span class="m">${i*6} to ${i*6+6} s</span>`+[...R].reverse().map(([p,r])=>`<br><i style="display:inline-block;width:14px;height:14px;background:${C[p]};margin-right:10px"></i>${D.PN[p]}: ${r.rate[i]} sent, ${r.t[i].toFixed(1)} on time, ${r.rtt[i].toFixed(0)} ms`).join(''),e)};m.onmouseleave=()=>D.tip();
  const best=j=>Math.max(...R.map(([,r])=>r.s[j]));$('#cpt',el).innerHTML=`<table style="width:100%;font-size:27px"><thead><tr><th style="padding:8px 0"></th><th style="padding:8px 14px">Fault</th><th style="padding:8px 0">Whole run</th></tr></thead><tbody>${ORD.filter(k=>q.on.includes(k)).map(k=>{const r=run(q.sc,q.ra,q.arm,k,q.id).s,td=j=>`<td class="mono" style="padding:7px ${j===1?14:0}px;color:${r[j]===best(j)?C.ink:C.mut};font-weight:${r[j]===best(j)?700:400}">${r[j].toFixed(2)}</td>`;return`<tr><td style="padding:7px 0"><i style="display:inline-block;width:16px;height:16px;background:${C[k]};margin-right:12px"></i>${D.PN[k]}</td>${td(1)}${td(6)}</tr>`}).join('')}</tbody></table>`},
 head(t){const x=84+t/96*(this.W-92),c=$('#cpr',this.el),h=$('#cph',this.el);if(c)c.setAttribute('width',x);if(h){h.setAttribute('x1',x);h.setAttribute('x2',x);h.style.opacity=t>=96?0:1}}});

/* j */
const CT=[['missing','Reports lost','The path is healthy and the report never arrives. Track, Hard and Simple all fall back to 37.5, so they lose 6 to 18% against D100. This is the price of caution.'],['mixed','Mixed fault','Obstruction, relay load and another sender together. Simple is best in G7 to G10, Hard in G11. Track is third in four scenes and second in G11.'],['hidden','Moved competitor','The other sender stands elsewhere. This is not a hidden-terminal test: R overheard at least 25,754 of its frames in every one of the 125 runs.'],['ext10','Other sender, 10 Mbit/s','Lighter competition than the main test. Track stays above D100 in all five scenes.'],['ext25','Other sender, 25 Mbit/s','Track stays above D100 in all five scenes.'],['ext55','Other sender, 55 Mbit/s','Heavy competition. Everything delivers less, and Track stays above D100.']];
B('b-controls','Controls: missing reports, mixed, loads, placement','Control runs, including where Track is not best',`<div class="abs seg" id="ctc" style="left:96px;top:170px"></div><div class="abs" id="ctt" style="left:96px;top:270px;width:1120px"></div><p class="abs lead" id="ctd" style="left:1290px;top:280px;width:534px"></p>`,{src:[['recorded','Fixed MCS 5, five run numbers per control. Mbit/s on time during the fault. The highest mean is underlined.']],
 init(el,s){s.show=a=>{const[,,t]=CT.find(c=>c[0]===a);$('#ctd',el).textContent=t;$('#ctt',el).innerHTML=`<table style="width:100%;font-size:34px"><thead><tr><th>Scene</th>${ORD.map(p=>`<th>${D.PN[p]}</th>`).join('')}</tr></thead><tbody>${G.map(g=>{const v=ORD.map(p=>D.mean([1,2,3,4,5].map(i=>run(g,'fixed',a,p,'6210'+i).s[1]))),m=Math.max(...v);return`<tr><td>${g} ${D.SN[g]}</td>${v.map((x,k)=>`<td class="mono" style="${x>m-.005?`color:var(--ink);font-weight:700;box-shadow:inset 0 -5px ${C[ORD[k]]}`:'color:var(--mut)'}">${x.toFixed(2)}</td>`).join('')}</tr>`}).join('')}</tbody></table>`};
  D.seg($('#ctc',el),'',CT.map(c=>[c[0],c[1].replace('Other sender, ','Other, ')]),'missing',s.show);s.show('missing')}});

/* k */
B('b-capture','Why strong links deliver late: a hypothesis','Why can a 33 dB link deliver late? A hypothesis.',`<div class="abs" id="cpa" style="left:96px;top:190px"></div>`+box(`<p class="lead"><b>Seen in the data.</b> When S and R transmit together, D keeps R’s frame only if R arrives clearly stronger.</p><p class="lead" style="margin-top:22px">Timeouts on R–D jump when R’s advantage at D falls to about 2 dB or less. This happens at any SNR from 17 to 60 dB.</p><p class="lead" style="margin-top:22px"><b style="color:${C.late}">Status: not proven.</b> It was found after the experiments. It matches what is known as physical-layer capture, but no run changed S–D alone.</p>`,200,594,1230),{src:[['derived','Post hoc. Constant 50 Mbit/s source, MCS 5, ten run numbers per state.']],
 init(el){const L=ST.capture.states||ST.capture,W=1090,H=740,x0=96,y0=40,w=W-x0-30,h=H-y0-100,X=v=>x0+(v+22)/42*w,Y=v=>y0+h-v/1.15*h;let b='';for(const v of[0,.25,.5,.75,1])b+=`<line class="grid" x1="${x0}" x2="${x0+w}" y1="${Y(v)}" y2="${Y(v)}"/><text class="num" x="${x0-14}" y="${Y(v)+9}" text-anchor="end">${v}</text>`;
  for(const v of[-20,-10,0,10,20])b+=`<line class="${v?'grid':'axis'}" x1="${X(v)}" x2="${X(v)}" y1="${y0}" y2="${y0+h}"/><text class="num" x="${X(v)}" y="${y0+h+38}" text-anchor="middle">${v<0?'−'+-v:v}</text>`;b+=`<text x="${x0+w/2}" y="${H-14}" text-anchor="middle">R received stronger than S at D by, dB</text><text class="b ink" x="0" y="20">R–D timeouts per S–R timeout</text>`;
  L.forEach(q=>{const o=q.state!=='healthy',x=X(q.margin_db),y=Y(q.ratio),c=o?C.late:C.ok,near=q.scene==='G11'&&o,top=Y(q.rmax)-14-y,[dx,dy,an]=({G10w:[0,50,'middle'],G9w:[0,50,'middle'],G7w:[-4,50,'end'],G11h:[20,10,'start'],G7h:[18,14,'start'],G10h:[4,-46,'start'],G8h:[0,top,'middle'],G9h:[-2,top-30,'start'],G8w:[4,top,'end']})[q.scene+(o?'w':'h')]||[0,0,'middle'];b+=`<line x1="${x}" x2="${x}" y1="${Y(q.rmin)}" y2="${Y(q.rmax)}" stroke="${c}" stroke-width="3.5"/><circle cx="${x}" cy="${y}" r="11" fill="${c}"/>${near?'':`<text class="ink" x="${x+dx}" y="${y+dy}" text-anchor="${an}">${q.scene}, ${q.snr_db.toFixed(0)} dB</text>`}`});
  b+=`<circle cx="${x0+30}" cy="${y0+h-78}" r="10" fill="${C.ok}"/><text x="${x0+52}" y="${y0+h-68}">clear</text><circle cx="${x0+30}" cy="${y0+h-36}" r="10" fill="${C.late}"/><text x="${x0+52}" y="${y0+h-26}">blocked. Labels give the SNR</text>`;$('#cpa',el).innerHTML=D.svg(W,H,b)}});

/* l */
B('b-g11','The G11 protocol amendment','One rule changed after validation. Here is exactly what.',box(rows([
 ['The first rule','Every scene must deliver more than 90% on time when nothing is wrong.'],
 ['What happened','In G11 with MCS 5, only 66.4% arrived on time in validation, although final loss was 0.10%.'],
 ['What I changed','Low on-time delivery became a warning. The scene must still lose less than 10% in the end.',C.late],
 ['When','After seeing 235 validation runs, and before any evaluation run.'],
 ['What I did not change','The scene, the controllers, the metric and the schedule.'],
 ['Why keep G11','Removing the scene that looked bad would have been the easier choice, and a worse one.']],'440px'),176)+box(`<table style="width:100%;font-size:32px"><thead><tr><th>Track against D100, positive means</th><th>During the fault</th><th>Whole run</th></tr></thead><tbody><tr><td>All five scenes</td><td class="mono">10 of 10</td><td class="mono">6 of 10</td></tr><tr><td>Without G11</td><td class="mono">8 of 8</td><td class="mono">4 of 8</td></tr></tbody></table>`,720),{src:[['derived','Track against D100, both radios. Sensitivity check added later.']]});

/* m */
B('b-transfer','V9.1 and G3: thresholds that did not transfer','The diagnosis did not survive a 1 dB change',box(tbl(['Balanced recall','Known setup C','New room G3'],[['Round trip only','0.775','0.113'],['Round trip and failed frames','1.000','0.375'],['Failed frames only','1.000','0.500']],33)+`<p class="lead" style="margin-top:34px">Always answering with the same cause scores 0.500. So in the new room, the learned limits were no better than a constant answer.</p>`,190,900)+box(`<p style="font:700 40px/1.2 var(--disp)">What was different?</p><p class="lead" style="margin-top:14px">The wall cost 94.75 dB in C and 93.69 dB in G3. Changing only that value back gave 20 of 20 correct wall labels.</p><p class="lead" style="margin-top:22px">The limits had been fitted to one room. A small change moved the data to the other side.</p><p class="lead" style="margin-top:22px"><b>Lesson:</b> test the action, not only the label. This led to V10 and to rules that need no label.</p>`,190,740,1084),{src:[['derived','20 run numbers per cause. C at 5.21 GHz, G3 at 5.19 GHz.']]});

/* n */
B('b-evolution','Research evolution, V9 to V13','Each step answered one question and opened the next',box(tbl(['Step','Question','What we saw','What changed next'],[
 ['Packet check','Do the simulated packets add up?','Counters match at every node','Trust the counters, then study control'],
 ['V9, V9.1','Can the sender tell the cause?','Recall 0.78 from round trips, 1.00 with a relay summary','Try a new room'],
 ['G3','Do the limits transfer?','No. Recall fell to 0.375','Ask if the label is even needed'],
 ['V10','Does a correct label help the action?','60 of 60 correct, and 23% less on time (C)','Drop the label'],
 ['V11','How deep should the cut be?','D100: the 100 ms warning sets the depth','Try a fault that lasts longer'],
 ['V12','What if the fault outlasts the cut?','Track ahead by 2.27 to 4.74 in the fault, −0.03 to +0.66 over the run','Try new rooms and an adaptive radio'],
 ['V13','Does it hold in five rooms?','Ahead in 10 of 10 in the fault, in 6 of 10 over the run','Isolate recovery speed, test hardware']],29,[12,25,38,25]),176),{src:[['derived','Different versions used different setups. Compare within a row, not between rows. Differences in Mbit/s.']]});

/* o */
B('b-related','Related research','Where this work stands',box(tbl(['Study','What it covers','What I measure in addition'],[
 ['Kriara and others, 2012 (closest)','Even an ideal cause detector may not be needed for Wi-Fi link adaptation','The sending rate of the application, before a relay, with a deadline and a recovery period'],
 ['Cen 2003, Rayanchu 2008, Leith 2010','Telling congestion, collisions and weak signal apart','What happens after the label, when an action follows'],
 ['Sprout, 2013','Forecasts a mobile link to keep delay under 100 ms','Fault and recovery in one account. No performance comparison'],
 ['Zhuge, 2022','Faster feedback for real-time wireless traffic','A slow six-second loop, studied but not improved'],
 ['GCC, SCReAM, NADA, BBR','Complete rate control for real traffic','Nothing better is claimed. They were not run'],
 ['Law, 2026','Why home Wi-Fi has delay spikes','How five rules behave across one spike and its end']],30,[24,37,39]),176)+box('<p class="lead">My search was targeted, not complete. I found no earlier study with this exact combination, and I do not claim to be the first.</p>',860));

/* p */
B('b-field','The first version: iperf3 at home','What the first version could and could not show',box(rows([
 ['The question','Can a sender on a home mesh pick its own UDP rate from iperf3 reports?'],
 ['The controller','Loss up to 1% and goodput of 95% count as clean. Otherwise cut by 20%. After two clean bursts, add 12 Mbit/s.'],
 ['One recorded trace','207.5 Mbit/s with 0.09% loss, then 1.02% loss, then 166, 166 and 178 Mbit/s.'],
 ['Two paired tests at home','The adaptive rate lost less in one of two. The fixed rate delivered more in both.',C.late],
 ['What was missing','The wireless hop was not measured alone, and the cause of each slowdown stayed unknown.'],
 ['What it led to','A simulation where the cause is known, and the same fault can be replayed with another rule.',C.ok]],'480px'),176)+box('<p class="lead">No home measurement is used in the final results. iperf3 itself was not modified.</p>',850),{src:[['recorded','Files of the first project version. Upstream tool: ESnet iperf3, github.com/esnet/iperf.']]});

/* q */
B('b-future','Limitations and next steps','What I would do next',box(rows([
 ['Separate cut and recovery','Give Track and D100 the same cut, and change only the way back. Today they differ in both.'],
 ['Recover faster','Test a quicker climb that stops at the first new warning. No result exists yet.'],
 ['Real devices','Two routers and a relay, the same reports, the same rules. It may not match the simulation.'],
 ['Known controllers','Run SCReAM or GCC on the same faults before any claim against them.'],
 ['More rooms','Five designed rooms cannot represent buildings in general. Real floor plans could.'],
 ['Moving obstacles','Today the loss changes once. People and doors change it many times.'],
 ['The capture idea','Change only S–D and see if the late data follows.']],'470px'),176));

/* r. Break-even fault length. Values from data/breakeven.csv, condition relay. Post hoc, see tools/breakeven.py */
const BE=[['G7',42.86,39.10,46.50],['G8',44.18,40.85,46.96],['G9',45.78,41.85,49.20],['G10',42.67,38.50,46.99],['G11',25.46,22.47,28.60],['G4',34.98,32.31,37.65],['G5',33.67,30.44,36.81],['G6',34.29,31.67,36.99]];
D.BE=BE;
const beSvg=()=>{const x=v=>150+v*13.2,T=(a,b,t,o='')=>`<text x="${a}" y="${b}" font-size="26" fill="${C.mut}" ${o}>${t}</text>`;let s='';
 s+=`<rect x="${x(36)}" y="56" width="${x(60)-x(36)}" height="524" fill="#131c2d"/>`;
 for(const v of[0,12,24,36,48,60])s+=`<line x1="${x(v)}" x2="${x(v)}" y1="56" y2="580" stroke="${v===36?C.ink:'#22304a'}" stroke-width="${v===36?3:1.5}"/>`+T(x(v),618,v,'text-anchor="middle"');
 s+=T(x(36)-14,40,'tested: 36 s','text-anchor="end"')+T(x(36)+14,40,'longer: not simulated')+T(x(30),660,'fault length at break-even, s','text-anchor="middle"');
 BE.forEach(([n,m,a,b],i)=>{const y=96+i*58+(i>4?36:0),c=i>4?C.mut:C.track||C.cy||'#1fb0d0';
  s+=`<text x="60" y="${y+10}" font-size="30" font-weight="600" fill="${i>4?C.mut:C.ink}">${n}</text><line x1="${x(a)}" x2="${x(b)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="6" stroke-linecap="round"/><circle cx="${x(m)}" cy="${y}" r="12" fill="${c}" stroke="#0b101a" stroke-width="3"/>`+(m>36.5||i===4?`<text x="${x(b)+16}" y="${y+10}" font-size="30" fill="${C.ink}">${m.toFixed(0)}</text>`:`<text x="${x(a)-16}" y="${y+10}" font-size="30" text-anchor="end" fill="${C.mut}">${m.toFixed(0)}</text>`)});
 s+=`<line x1="60" x2="${x(60)}" y1="374" y2="374" stroke="#22304a" stroke-width="1.5"/>`;
 return `<svg class="abs" role="img" aria-label="Break-even fault length for eight scenes, busy relay, MCS 5" style="left:60px;top:176px;width:980px;height:680px" viewBox="0 0 980 680" font-family="var(--text)">${s}</svg>`};
B('b-breakeven','When does slowing down pay off?','How long must the fault last before Track pays off?',beSvg()+box(rows([
 ['First 25 s','No lead yet. Both rules detect the fault and cut together.'],
 ['After that','Track leads D100 by about 14 Mbit/s, steady from cycle to cycle.'],
 ['Recovery','The slow climb costs 280 to 313 Mbit in G7 to G10. G11 pays only 54.',C.late],
 ['Break-even','36 − (net result over the run ÷ steady lead).',C.ok],
 ['G4 to G6','Scenes of the earlier study V12. The method carries over, the number does not.']],'210px'),190,730,1094)+
 box('<p class="lead"><b>An estimate made after the experiments.</b> It assumes the fault stays the same. With another sender the lead fades, so it does not hold there.</p>',880),{src:[['derived','Track minus D100, busy relay, MCS 5. 10 paired runs per scene, 20 in V12. 95% intervals.']]});
})();
