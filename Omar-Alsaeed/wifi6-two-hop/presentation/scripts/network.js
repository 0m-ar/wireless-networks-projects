/* Conceptual packet animation: one shared channel, three queues, random access, retries.
   It illustrates mechanisms only. No number drawn here is a result. */
(function(){
'use strict';
const D=window.Deck,C=D.C;
const OWN={S:C.ok,R:'#c8d6e6',X:C.lost,L:C.load};
class Net{
 constructor(cv,{x=0,y=0,w=1180,h=640,compact=false}={}){Object.assign(this,{cv,x,y,w,h,compact});const a=h*(compact?.60:.62);
  this.P={S:[w*.10,a],R:[w*.48,a],D:[w*.88,a],X:[w*.50,h*.17],Y:[w*.84,h*.17]};this.rnd=D.rng(7);this.mode='healthy';this.reset()}
 reset(){this.q={S:[],R:[],X:[]};this.t=0;this.next={S:0,X:0,L:0};this.tx=null;this.idle=.1;this.log=[];this.done={ok:0,late:0,retry:0,lost:0};this.fx=[];this.rep=0;this.gap=0}
 set(m){this.mode=m;this.reset()}
 get f(){const m=this.mode;return{wall:m==='wall'||m==='mixed',ext:m==='external'||m==='mixed',load:m==='relay',miss:m==='missing'}}
 tick(dt){const u=dt*7.2,f=this.f;let left=u;while(left>0){const s=Math.min(left,.12);left-=s;this.adv(s,f)}}
 adv(s,f){this.t+=s;const q=this.q,r=this.rnd;
  if(this.t>=this.next.S){q.S.push({o:'S',b:this.t});this.next.S+=2.7}
  if(f.ext&&this.t>=this.next.X){if(q.X.length<6)q.X.push({o:'X',b:this.t});this.next.X+=2.5}else if(!f.ext)this.next.X=this.t;
  if(f.load&&this.t>=this.next.L){if(q.R.length<14)q.R.push({o:'L',b:this.t});this.next.L+=2.5}else if(!f.load)this.next.L=this.t;
  if(q.S.length>14){q.S.shift();this.done.lost++}if(q.R.length>14){q.R.pop();this.done.lost++}
  for(const e of this.fx)e.a+=s;this.fx=this.fx.filter(e=>e.a<e.l);
  if(this.tx){const x=this.tx;x.a+=s/x.d;if(x.a>=1){if(x.fail){this.done.retry++;this.fx.push({k:'x',x:x.to,a:0,l:1.4,from:x.from})}else{this.q[x.from].shift();this.fx.push({k:'ack',from:x.to,to:x.from,a:0,l:.9});
     if(x.from==='S')q.R.push(x.p);else if(x.from==='R'&&x.p.o==='S'){const late=this.t-x.p.b>14;this.done[late?'late':'ok']++;this.fx.push({k:late?'late':'ok',x:'D',a:0,l:1.6})}}
    this.log.push({o:x.p.o==='L'?'L':x.from,f:x.fail,t:this.t,d:x.d});if(this.log.length>90)this.log.shift();this.tx=null;this.idle=.14}}
  else{this.idle-=s;if(this.idle<=0){const c=['S','R','X'].filter(k=>q[k].length);if(c.length){const k=c[Math.floor(r()*c.length)],p=q[k][0];const fail=k==='R'&&f.wall&&r()<.48;this.tx={from:k,to:{S:'R',R:'D',X:'Y'}[k],p,a:0,d:1,fail}}}}
  this.rep+=s;if(this.rep>26)this.rep=0}
 draw(){const{g}=this.cv,P=this.P,f=this.f;g.save();g.translate(this.x,this.y);
  const line=(a,b,c,w=3,dash)=>{g.strokeStyle=c;g.lineWidth=w;g.setLineDash(dash||[]);g.beginPath();g.moveTo(...P[a]);g.lineTo(...P[b]);g.stroke();g.setLineDash([])};
  line('S','R',C.line,4);line('R','D',C.line,4);if(f.ext)line('X','Y',C.line,4);
  if(f.ext&&this.tx&&this.tx.from==='X'){const[x,y]=P.X,m=Math.hypot(P.R[0]-x,P.R[1]-y)*1.12;g.strokeStyle=C.lost;for(let i=0;i<3;i++){const k=(this.tx.a+i/3)%1;g.globalAlpha=.45*(1-k);g.lineWidth=2.5;g.beginPath();g.arc(x,y,m*k,0,7);g.stroke()}g.globalAlpha=1}
  if(f.wall){const x=(P.R[0]+P.D[0])/2+this.w*.03,y=P.R[1];g.fillStyle=C.late;g.fillRect(x-9,y-74,18,148);D.text(g,'obstruction',x,y+108,{size:28,color:C.late,align:'center'})}
  const N={S:['S','source'],R:['R','relay'],D:['D','destination'],X:['X','other sender'],Y:['Y','other receiver']};
  for(const k in N){const ex=k==='X'||k==='Y';if(ex&&!f.ext&&this.compact)continue;const[x,y]=P[k];g.globalAlpha=ex&&!f.ext?.28:1;g.fillStyle=C.bg;g.strokeStyle=ex?C.lost:C.ink;g.lineWidth=4;g.beginPath();g.arc(x,y,36,0,7);g.fill();g.stroke();
   D.text(g,N[k][0],x,y+2,{size:34,weight:700,color:C.ink,align:'center',base:'middle',font:'Red Hat Display'});D.text(g,N[k][1],x,ex?y-52:y+72,{size:28,align:'center'});g.globalAlpha=1}
  const col=p=>p.o==='S'?(this.t-p.b>14?C.late:C.ok):OWN[p.o];
  for(const k of['S','R','X']){if(k==='X'&&!f.ext)continue;const[x,y]=P[k];this.q[k].forEach((p,i)=>{if(i===0&&this.tx&&this.tx.from===k)return;g.fillStyle=col(p);const c=i%7,r=Math.floor(i/7);if(k==='X')g.fillRect(x-60-(c*20),y-8+r*20,15,15);else g.fillRect(x-68+c*20,y-66-r*20,15,15)})}
  if(this.tx){const x=this.tx,[ax,ay]=P[x.from],[bx,by]=P[x.to];let k=.1+.8*x.a;const px=ax+(bx-ax)*k,py=ay+(by-ay)*k;g.globalAlpha=x.fail&&x.a>.62?1-(x.a-.62)/.4:1;g.fillStyle=col(x.p);g.fillRect(px-15,py-10,30,20);g.globalAlpha=1}
  for(const e of this.fx){const k=e.a/e.l;if(e.k==='ack'){const[ax,ay]=P[e.from],[bx,by]=P[e.to];g.globalAlpha=.8;g.strokeStyle=C.ink;g.lineWidth=3;const q=.1+.8*k,x=ax+(bx-ax)*q,y=ay+(by-ay)*q+20;g.beginPath();g.moveTo(x-7,y);g.lineTo(x+7,y);g.stroke();g.globalAlpha=1}
   else if(e.k==='x'){const[ax,ay]=P[e.from],[bx,by]=P[e.x];const x=ax+(bx-ax)*.72,y=ay+(by-ay)*.72-26;g.globalAlpha=1-k;g.strokeStyle=C.lost;g.lineWidth=5;g.beginPath();g.moveTo(x-10,y-10);g.lineTo(x+10,y+10);g.moveTo(x+10,y-10);g.lineTo(x-10,y+10);g.stroke();g.globalAlpha=1}
   else{const[x,y]=P.D;g.globalAlpha=1-k;g.strokeStyle=e.k==='ok'?C.ok:C.late;g.lineWidth=5;g.beginPath();g.arc(x,y,38+26*k,0,7);g.stroke();g.globalAlpha=1}}
  /* destination report and relay summary */
  if(!this.compact){const k=this.rep/9,yy=P.D[1]+132;if(this.rep<9){const x=P.D[0]+(P.S[0]-P.D[0])*k;const bad=f.miss&&k>.4;if(!(f.miss&&k>.55)){g.fillStyle=bad?C.lost:C.ink;g.fillRect(x-22,yy-12,44,24);g.fillStyle=C.bg;for(let i=0;i<3;i++)g.fillRect(x-15,yy-7+i*6,30,2)}
    D.text(g,f.miss?'report lost: the sender gets nothing':'report from D to S (8 bytes, once per cycle)',this.w*.49,yy+46,{size:28,align:'center',color:f.miss?C.lost:C.mut})}
   else if(this.rep<15&&!f.miss){const z=(this.rep-9)/6,x=P.R[0]+(P.S[0]-P.R[0])*z;g.fillStyle=C.load;g.fillRect(x-18,yy-10,36,20);D.text(g,'relay summary (40 bytes, diagnosis rules only)',this.w*.49,yy+46,{size:28,align:'center'})}
   else D.text(g,f.miss?'two missing reports: cap at 37.5 Mbit/s':'reports and probes share the same channel',this.w*.49,yy+46,{size:28,align:'center'})}
  g.restore()}
 /* who used the channel recently */
 strip(x,y,w,h){const{g}=this.cv;g.fillStyle='#121b2b';g.fillRect(x,y,w,h);const span=30;for(const e of this.log){const b=x+w-(this.t-e.t+e.d)/span*w,wd=e.d/span*w-2;if(b<x)continue;g.fillStyle=OWN[e.o];g.globalAlpha=e.f?.35:1;g.fillRect(b,y,wd,h);g.globalAlpha=1;if(e.f){g.strokeStyle=C.lost;g.lineWidth=3;g.strokeRect(b+1.5,y+1.5,wd-3,h-3)}}}
}
D.Net=Net;D.OWN=OWN;
})();
