/* One shared WebGL view, moved between slides. Walls, nodes and obstructions of G7 to G11 come from data/scenes.js
   (the archived Sionna RT scene files) and are never moved or rescaled.
   Axis mapping: scene (x,y,z) metres -> three (x, z, -y).
   Drawn only for the eye: surface finishes, lighting, slate-coloured furniture and stairs, device size, packets. */
(function(){
'use strict';
const D=window.Deck,T=window.THREE,$=D.$;
const P=p=>new T.Vector3(p[0],p[2],-p[1]);
const COL={S:0x56d6b4,R:0xf6f2ea,D:0x19b0d0,X:0xff6464,Y:0xf2a0a0};
const CUT=1.15;                       /* walls are drawn solid up to this height, then as outlines */
const WALL=/^(ext|int|flat|kit|core|meet|room|part)/;
D.webgl=(()=>{try{const c=document.createElement('canvas');return !!(window.WebGLRenderingContext&&(c.getContext('webgl2')||c.getContext('webgl')))&&!/[?&]no3d/.test(location.search)}catch(e){return false}})();

/* ---------- small procedural textures, 256 px, one tile = 1 m ---------- */
const TX={};
function tex(n){if(TX[n])return TX[n];const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d'),r=D.rng(n.length*97+n.charCodeAt(0));
 const fill=h=>{g.fillStyle=h;g.fillRect(0,0,256,256)},grain=(a,k)=>{for(let i=0;i<k;i++){g.fillStyle=`rgba(${r()<.5?'0,0,0':'255,255,255'},${a*r()})`;g.fillRect(r()*256,r()*256,1+r()*2,1+r()*2)}};
 if(n==='wood'){for(let i=0;i<6;i++){const y=i*256/6;g.fillStyle=['#a87b50','#b58659','#9d7148','#b08053','#a37549','#ba8c5e'][i];g.fillRect(0,y,256,43);g.fillStyle='rgba(50,28,10,.45)';g.fillRect(0,y,256,1.6);g.fillRect((i*97+40)%256,y,1.6,43);for(let j=0;j<16;j++){g.fillStyle=`rgba(60,35,15,${.10*r()})`;g.fillRect(0,y+r()*42,256,1)}}}
 else if(n==='brick'){fill('#8b4d3a');for(let j=0;j<12;j++)for(let i=-1;i<5;i++){g.fillStyle=['#a65f48','#b06a50','#9b5741','#ab6349'][Math.floor(r()*4)];g.fillRect(i*64+(j%2)*32+1.5,j*21.33+1.5,61,18.3)}grain(.10,900)}
 else if(n==='carpet'){fill('#46566e');for(let j=0;j<2;j++)for(let i=0;i<2;i++){g.fillStyle=(i+j)%2?'#4b5c75':'#425168';g.fillRect(i*128,j*128,128,128)}grain(.13,2600)}
 else if(n==='terrazzo'){fill('#a9a59c');for(let i=0;i<420;i++){g.fillStyle=['#8c877d','#c4beb2','#77736b','#b79c82'][Math.floor(r()*4)];g.fillRect(r()*256,r()*256,2+r()*4,2+r()*3)}}
 else if(n==='concrete'){fill('#93989e');for(let i=0;i<40;i++){g.fillStyle=`rgba(${r()<.5?'60,65,72':'200,205,210'},.022)`;g.beginPath();g.arc(r()*256,r()*256,18+r()*46,0,7);g.fill()}grain(.09,1500)}
 else if(n==='ribs'){for(let i=0;i<8;i++){g.fillStyle=i%2?'#aab4be':'#8d98a4';g.fillRect(i*32,0,32,256);g.fillStyle='rgba(255,255,255,.22)';g.fillRect(i*32,0,3,256)}}
 else fill('#ffffff');
 const t=TX[n]=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t}
/* box whose texture coordinates are metres */
function box(w,h,d){const g=new T.BoxGeometry(w,h,d),p=g.attributes.position,n=g.attributes.normal,u=g.attributes.uv;for(let i=0;i<p.count;i++){const ax=Math.abs(n.getX(i))>.5,ay=Math.abs(n.getY(i))>.5;u.setXY(i,ax?p.getZ(i):p.getX(i),ay?p.getZ(i):p.getY(i))}return g}
const FLOOR={G7:'wood',G8:'carpet',G9:'terrazzo',G10:'wood',G11:'concrete'};
const std=o=>new T.MeshStandardMaterial(Object.assign({roughness:.85,metalness:0},o));
function material(m,sc,kind){
 if(kind==='floor')return std({map:tex(FLOOR[sc]||'concrete'),color:FLOOR[sc]==='wood'?0xc9bfb2:0xe2e4ea,roughness:sc==='G9'?.45:.8});
 switch(m){case'brick':return std({map:tex('brick'),color:0xbfaea6,roughness:.95});case'plasterboard':return std({color:0xe9e2d6});case'concrete':return std({map:tex('concrete'),color:0xe8e8ea});
  case'glass':return std({color:0x9fd4ea,transparent:true,opacity:.28,roughness:.08,metalness:.1,depthWrite:false});case'wood':case'chipboard':return std({color:0xc79a67,roughness:.6});
  case'metal':return kind==='wall'?std({map:tex('ribs'),metalness:.55,roughness:.5}):std({color:0xb9c3ce,metalness:.8,roughness:.36});default:return std({color:0xb8bcc2})}}

class View{
 constructor(){
  this.ok=D.webgl&&!!T;this.host=null;this.mode='persp';this.spin=true;this.labels=true;this.traffic=true;this.other=false;this.ray=false;this.obs=false;this.impA=0;this.t=0;this.shift=null;
  if(!this.ok)return;
  try{this.r=new T.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:true})}catch(e){this.ok=false;return}
  const r=this.r;r.setClearColor(0x0a0f1a,1);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.12;r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.shadowMap.autoUpdate=false;
  this.s=new T.Scene();this.s.fog=new T.Fog(0x0a0f1a,60,160);this.cam=new T.PerspectiveCamera(32,1.6,.1,500);
  const pm=new T.PMREMGenerator(r);this.s.environment=pm.fromScene(new T.RoomEnvironment(),.04).texture;this.s.environmentIntensity=.24;pm.dispose();
  this.s.add(new T.HemisphereLight(0xa9c2ee,0x2c2a33,.6));const L=this.sun=new T.DirectionalLight(0xffe0b8,3.1);L.castShadow=true;L.shadow.mapSize.set(2048,2048);L.shadow.bias=-.0006;L.shadow.normalBias=.03;this.s.add(L,L.target);
  const o=this.o=new T.OrbitControls(this.cam,r.domElement);o.enableDamping=true;o.dampingFactor=.09;o.enablePan=false;o.maxPolarAngle=1.5;o.addEventListener('start',()=>{this.spin=false;this.fly=null});
  r.domElement.style.position='absolute';this.lh=document.createElement('div');this.lh.className='labs';
 }
 quality(){if(!this.ok)return;const r=this.r;r.shadowMap.enabled=!D.low;this.sun.castShadow=!D.low;this.s.traverse(o=>{if(o.material)o.material.needsUpdate=true});this.fit();r.shadowMap.needsUpdate=true}
 /* put the view into a slide; the previous slide keeps a still image */
 mount(host,w,h,{shift=null,controls=true,labels=true}={}){
  if(this.host&&this.host!==host)this.unmount();this.host=host;this.w=w;this.h=h;this.labels=labels;this.shift=shift;
  if(!this.ok){if(!host._cv){host._cv=D.canvas(host,w,h)}this.cv=host._cv;return}
  if(this.r.domElement.parentNode!==host){host.appendChild(this.r.domElement);host.appendChild(this.lh)}this.o.enabled=controls;this.r.domElement.style.pointerEvents=controls?'auto':'none';this.fit()}
 unmount(){const h=this.host;if(!h||!this.ok)return;this.grab(h);this.host=null}
 grab(h){if(!h._still){h._still=document.createElement('canvas');h._still.style.cssText='position:absolute;inset:0;width:100%;height:100%';h.prepend(h._still)}const c=h._still,g=this.r.domElement;c.width=Math.min(960,g.width);c.height=Math.round(c.width*g.height/g.width);c.getContext('2d').drawImage(g,0,0,c.width,c.height)}
 fit(){if(!this.ok||!this.w)return;this.r.setPixelRatio(D.low?Math.min(1,D.scale):Math.min(1.5,Math.max(.5,D.scale*(window.devicePixelRatio||1))));this.r.setSize(this.w,this.h);this.cam.aspect=this.w/this.h;if(this.shift)this.cam.setViewOffset(this.w,this.h,this.shift[0],this.shift[1],this.w,this.h);else this.cam.clearViewOffset();this.cam.updateProjectionMatrix()}
 clear(){if(!this.root)return;this.s.remove(this.root);this.root.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)[].concat(o.material).forEach(m=>m.dispose());if(o.isInstancedMesh)o.dispose()});this.root=null}
 load(id,intro=true){
  this.id=id;const S=this.data=typeof id==='string'?window.SCENES[id]:id;this.impA=this.obs?1:0;this.t=0;
  if(!this.ok){this.draw2d();return}
  this.clear();const G=this.root=new T.Group(),[W,H,Z]=S.size;this.R=Math.hypot(W,H,Z)/2;this.cull=[];
  this.cy=-this.R*(S.build?.10:.06);this.o.target.set(0,this.cy,0);const add=(g,m,sh=true)=>{const o=new T.Mesh(g,m);o.castShadow=sh&&!m.transparent;o.receiveShadow=true;G.add(o);return o};this.addM=add;
  const ghost=(pts)=>{const g=new T.BufferGeometry(),v=pts.map(P);g.setAttribute('position',new T.Float32BufferAttribute([0,1,1,2,2,3,3,0].flatMap(i=>v[i].toArray()),3));const l=new T.LineSegments(g,new T.LineBasicMaterial({color:0x9fb2cc,transparent:true,opacity:.26}));G.add(l)};
  /* ground */
  const gd=new T.Mesh(new T.PlaneGeometry(400,400),new T.ShadowMaterial({opacity:.5}));gd.rotation.x=-Math.PI/2;gd.position.set(W/2,-.26,-H/2);gd.receiveShadow=true;G.add(gd);
  if(S.build)S.build(this,G,{T,P,box,std,tex,add});else this.archived(S,G,add,ghost,W,H,Z);
  this.devices(S,G);
  G.position.set(-W/2,-Z/2+(S.build?1:0),H/2);this.s.add(G);
  const q=this.R*1.05,c=this.sun.shadow.camera;this.sun.position.set(-.55*q*2,1.25*q*2,.75*q*2);this.sun.target.position.set(0,0,0);Object.assign(c,{left:-q,right:q,top:q,bottom:-q,near:.1,far:q*5});c.updateProjectionMatrix();this.s.fog.near=this.R*5;this.s.fog.far=this.R*12;
  this.setImp(this.impA);this.r.shadowMap.needsUpdate=true;this.buildLabels(S);this.view(this.mode,true,intro)}
 /* geometry from the archived scene file */
 archived(S,G,add,ghost,W,H,Z){
  const id=this.id,vert=(pts,z0,z1,th,mat)=>{const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),a=[Math.min(...xs),Math.max(...xs)],b=[Math.min(...ys),Math.max(...ys)],t=Math.max(th,.05);
    const ax=a[1]-a[0]<1e-6,o=add(box(ax?t:a[1]-a[0]+.001,z1-z0,ax?b[1]-b[0]+.001:t),mat);o.position.copy(P([(a[0]+a[1])/2,(b[0]+b[1])/2,(z0+z1)/2]));return o},
  flat=(pts,th,mat,top)=>{const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),w=Math.max(...xs)-Math.min(...xs),d=Math.max(...ys)-Math.min(...ys),t=Math.max(th,.02),o=add(box(w,t,d),mat);o.position.copy(P([Math.min(...xs)+w/2,Math.min(...ys)+d/2,pts[0][2]+(top?-t/2:0)]));return o};
  const M={},mt=(m,k)=>M[m+k]||(M[m+k]=material(m,id,k));
  for(const[n,m,pts,th]of S.ref){const z0=Math.min(...pts.map(p=>p[2])),z1=Math.max(...pts.map(p=>p[2])),isFlat=z1-z0<.01;
   if(/^(ceil|roof)/.test(n)){ghost(pts);continue}
   if(/^floor/.test(n)){flat(pts,th,mt(m,'floor'),true);continue}
   if(/^slab/.test(n)){const g=std({color:0xb9c4d4,transparent:true,opacity:.30,roughness:.5,depthWrite:false});flat(pts,th,g);ghost(pts);continue}
   if(isFlat){if(/^core/.test(n)&&z0>1){ghost(pts);continue}flat(pts,th,mt(m,'obj'));continue}
   if(!WALL.test(n)){vert(pts,z0,z1,th,mt(m,'obj'));continue}
   /* a wall of a two-floor building is cut once per floor */
   const lv=Z>5&&z1>3.3?[[0,3.2],[3.2,6.4]]:[[z0>=3.19?3.2:0,z1]];
   for(const[b,t]of lv){const a=Math.max(z0,b),c=Math.min(z1,b+CUT);if(c-a>.02)vert(pts,a,c,th,mt(m,'wall'))}ghost(pts)}
  this.decor(G,add,W,H,Z);
  /* obstruction: final position is the archived one, the movement is for the eye */
  const I=this.imp=new T.Group(),all=S.imp.flatMap(q=>q[2]),mn=[0,1,2].map(i=>Math.min(...all.map(p=>p[i]))),mx=[0,1,2].map(i=>Math.max(...all.map(p=>p[i]))),sz=mx.map((v,i)=>Math.max(v-mn[i],.07));
  const im=this.im=id==='G11'?std({map:tex('concrete'),color:0xffe0a8,emissive:0x6b4300,emissiveIntensity:.35,transparent:true}):std({color:0xffc861,metalness:.55,roughness:.38,emissive:0x6b4300,emissiveIntensity:.5,transparent:true});
  const b=new T.Mesh(box(...[sz[0],sz[2],sz[1]]),im);b.castShadow=true;b.receiveShadow=true;const ctr=mn.map((v,i)=>(v+mx[i])/2);I.add(b);this.ic=ctr;
  if(id==='G7'||id==='G9'){I.position.copy(P([mn[0],mn[1],0]));b.position.set(0,ctr[2],-(ctr[1]-mn[1]));const h=new T.Mesh(new T.BoxGeometry(.12,.05,.16),std({color:0x1a1206}));h.position.set(.06,1.05,-(sz[1]*.86));I.add(h);this.move=a=>{I.rotation.y=(1-a)*(id==='G7'?-1.45:1.45);im.opacity=.55+.45*a}}
  else if(id==='G10'){I.position.copy(P([mx[0],ctr[1],ctr[2]]));b.position.set(-sz[0]/2,.06,0);this.move=a=>{I.scale.x=Math.max(.03,a);im.opacity=.6+.3*a}}
  else{b.position.copy(P(ctr));const off=id==='G8'?[0,0,-5]:[0,0,3.4];this.move=a=>{I.position.set(off[0]*(1-a),0,off[2]*(1-a));im.opacity=D.ease(a*1.6);I.visible=a>.01}}
  G.add(I)}
 /* slate-coloured items: not part of the electromagnetic scene */
 decor(G,add,W,H,Z){const m=std({color:0x566379,roughness:.9}),b=(x,y,z,w,d,h)=>{const o=add(box(w,h,d),m);o.position.copy(P([x,y,z+h/2]));return o};
  if(this.id==='G7'){b(2.0,7.2,0,1.7,1.5,.42);b(2.0,7.75,.42,1.7,.4,.12);b(.5,7.3,0,.5,.5,.5);b(.62,1.2,0,.7,1.5,.74);b(5.2,7.45,0,2.2,.8,.42);b(5.2,7.78,.42,2.2,.16,.4);b(5.2,6.2,0,1.1,.6,.36);b(8.5,7.0,0,1.5,.9,.74);for(const[x,y]of[[8.1,6.2],[8.9,6.2],[8.1,7.75],[8.9,7.75]])b(x,y,0,.4,.4,.46)}
  if(this.id==='G10'){for(let i=0;i<13;i++)b(6.35+i*.19,2.05-0,0,.2,.82,.246*(i+1)-.02);b(2.4,9.2,0,2.1,.8,.42);b(14.2,8.8,3.2,1.8,1.6,.42);b(12,9.3,3.2,1.5,.6,.74)}
  if(this.id==='G11'){for(const[x,y]of[[1.2,4.6],[2.1,4.6],[1.65,5.4]])b(x,y,0,.8,.7,.55)}
  if(this.id==='G9')for(const x of[4,9,14,28,33,38])for(const y of[.03,2.97]){const o=b(x,y,0,.95,.05,1.15);o.castShadow=false}}
 devices(S,G){
  const r=this.nr=S.build?.30:Math.max(.17,this.R*(this.id==='G9'?.024:.018));this.N={};this.dev={};
  for(const k of['S','R','D','X','Y']){if(!S.nodes[k])continue;const p=P(S.nodes[k]),g=new T.Group(),c=COL[k];this.N[k]=p;
   const body=new T.Mesh(new T.RoundedBoxGeometry(r*2.1,r*.62,r*1.5,3,r*.14),std({color:0xf3f1ec,roughness:.4}));body.castShadow=true;g.add(body);
   const led=new T.Mesh(new T.BoxGeometry(r*1.6,r*.12,r*.05),new T.MeshBasicMaterial({color:c}));led.position.set(0,0,r*.77);g.add(led);
   const ring=new T.Mesh(new T.TorusGeometry(r*1.75,r*.13,10,44),new T.MeshBasicMaterial({color:c}));ring.rotation.x=Math.PI/2;g.add(ring);
   for(const s of[-1,1]){const a=new T.Mesh(new T.CylinderGeometry(r*.09,r*.09,r*1.9,8),std({color:0x20262f}));a.position.set(s*r*.8,r*1.1,-r*.45);a.rotation.z=-s*.16;g.add(a)}
   const fl=S.nodes[k][2]>3.2&&!S.build?3.2:0,h=S.nodes[k][2]-fl-r*.3;if(h>.2){const pole=new T.Mesh(new T.CylinderGeometry(r*.1,r*.1,h,8),std({color:0x8793a3,metalness:.6,roughness:.4}));pole.position.y=-h/2-r*.3;g.add(pole)}
   g.position.copy(p);G.add(g);this.dev[k]=g;if((k==='X'||k==='Y')&&!S.build)g.scale.setScalar(.8)}
  const N=this.N,tube=(a,b,c,w)=>{const m=new T.Mesh(new T.TubeGeometry(new T.LineCurve3(N[a],N[b]),1,r*w,8),new T.MeshBasicMaterial({color:c,transparent:true,opacity:.42,depthWrite:false}));G.add(m);return m};
  this.l1=tube('S','R',0x56d6b4,.16);this.l2=tube('R','D',0x56d6b4,.16);if(N.X){this.l3=tube('X','Y',0xff6464,.1);this.l3.visible=false}else this.l3=null;
  this.np=14;this.pk=new T.InstancedMesh(new T.BoxGeometry(r*1.05,r*.55,r*.55),new T.MeshBasicMaterial({color:0xffffff}),this.np*3+8);this.pk.frustumCulled=false;G.add(this.pk);this.ob=new T.Object3D();this.c1=new T.Color();
  /* straight line and single mirror reflections of the outer box: geometry only, not solver output */
  this.rays=new T.Group();if(!S.build){const A=S.nodes.R,B=S.nodes.D,[W,H,Z]=S.size;const ln=v=>this.rays.add(new T.Line(new T.BufferGeometry().setFromPoints(v),new T.LineBasicMaterial({color:0xc4b1ff,transparent:true,opacity:.85})));ln([P(A),P(B)]);
   for(const[ax,v]of[[0,0],[0,W],[1,0],[1,H],[2,0],[2,Z]]){const I=[...A];I[ax]=2*v-A[ax];const t=(v-I[ax])/(B[ax]-I[ax]);ln([P(A),P(I.map((c,i)=>c+(B[i]-c)*t)),P(B)])}}
  this.rays.visible=this.ray;G.add(this.rays)}
 buildLabels(S){this.lh.innerHTML='';this.L=[];const a=(t,p,c,f)=>{const e=document.createElement('div');e.className='lab '+c;e.innerHTML=t;this.lh.appendChild(e);this.L.push([e,p,c,f])};
  for(const k in this.N)a((S.names&&S.names[k])||k,this.N[k],'nd');
  const m=this.N.R.clone().lerp(this.N.D,this.id==='G10'?.75:.5);if(!S.build){a('',m,'db',e=>{const L=window.STUDY.links[this.id];e.textContent=(this.impA>.5?L.RD_obs:L.RD)[0].toFixed(1)+' dB';e.style.color=this.impA>.5?D.C.late:D.C.ink})}
  this.lh.style.display=this.labels?'':'none'}
 setImp(a){if(this.data.move)this.data.move(a,this);else if(this.move&&this.imp)this.move(D.ease(a));if(this.l2){const c=this.l2.material.color;c.setHex(0x56d6b4).lerp(new T.Color(0xffb52e),a);this.l2.material.opacity=.42-.16*a}if(this.r)this.r.shadowMap.needsUpdate=true}
 obstruct(v,now){this.obs=v;if(now||D.reduced||!this.ok){this.impA=v?1:0;if(this.ok)this.setImp(this.impA)}if(!this.ok)this.draw2d()}
 show(k,v){this[k]=v;if(!this.ok)return;if(k==='labels')this.lh.style.display=v?'':'none';if(k==='ray'&&this.rays)this.rays.visible=v;if(k==='other'&&this.l3)this.l3.visible=v}
 view(m,now,intro){this.mode=m;if(!this.ok){this.draw2d();return}const[W,H,Z]=this.data.size,as=this.w/this.h,f=Math.tan(16*Math.PI/180),need=(x,y)=>Math.max(x/2/as,y/2)/f*1.2;
  const dir=this.data.dir||{G9:[-.13,.46,.9],G10:[-.42,.60,.86]}[this.id]||[-.40,.74,.82];
  const p=m==='top'?new T.Vector3(0,need(W,H)+Z/2,.01):m==='side'?new T.Vector3(0,Z*.22,need(W,Math.max(Z*1.2,W*.14))+H/2):new T.Vector3(...dir).normalize().multiplyScalar(need(W*1.0,H*.78+Z*1.1)*(this.data.zoom||{G9:.93,G10:.90}[this.id]||1)+H*.32);
  this.o.maxDistance=p.length()*2.2;this.o.minDistance=this.R*.4;
  if((now&&!intro)||D.reduced){this.cam.position.copy(p);this.fly=null}else{if(now)this.cam.position.copy(p).applyAxisAngle(new T.Vector3(0,1,0),.55).multiplyScalar(1.45);this.fly={a:this.cam.position.clone(),b:p,t:0}}
  this.spin=m==='persp';if(now)this.render(0)}
 skip(){if(this.fly){this.cam.position.copy(this.fly.b);this.fly=null}this.impA=this.obs?1:0;if(this.ok&&this.data)this.setImp(this.impA)}
 frame(dt){if(!this.ok||!this.root)return;this.t+=dt;
  if(this.fly){this.fly.t+=dt/1.5;const k=D.ease(this.fly.t),{a,b}=this.fly,l=D.lerp(a.length(),b.length(),k);this.cam.position.copy(a).lerp(b,k).normalize().multiplyScalar(l);if(this.fly.t>=1)this.fly=null}
  else if(this.spin&&!D.reduced&&dt)this.cam.position.applyAxisAngle(new T.Vector3(0,1,0),Math.cos(this.t*.22)*.00055*dt*60);
  const g=this.obs?1:0;if(this.impA!==g&&dt){this.impA+=Math.sign(g-this.impA)*dt*.9;if(Math.abs(this.impA-g)<.02)this.impA=g;this.setImp(this.impA)}
  if(this.data.tick)this.data.tick(this.t,this,dt);this.render(this.t)}
 packets(t){const n=this.np,N=this.N,o=this.ob,c=this.c1,bad=this.impA>.6;let j=0;
  const put=(a,b,q,col,s=1,lift=0)=>{o.position.lerpVectors(a,b,q);o.position.y+=lift;o.lookAt(b.x,b.y+lift,b.z);o.rotateY(Math.PI/2);o.scale.setScalar(s);o.updateMatrix();this.pk.setMatrixAt(j,o.matrix);c.setHex(col);this.pk.setColorAt(j,c);j++};
  const none=()=>{o.scale.setScalar(0);o.updateMatrix();this.pk.setMatrixAt(j++,o.matrix)};
  const ok=0x56d6b4,late=0xffb52e,lost=0xff6464;
  for(let i=0;i<n;i++){const u=((t*.15+i/n)%1)*2,fail=bad&&i%2===0;if(!this.traffic){none();continue}
   if(u<1)put(N.S,N.R,.06+u*.88,ok);else{const q=u-1;if(!fail)put(N.R,N.D,.06+q*.88,bad?late:ok);else if(q<.42)put(N.R,N.D,.06+q/.42*.5,late);else if(q<.6)put(N.R,N.D,.56,lost,1-(q-.42)/.18);else put(N.R,N.D,.06+(q-.6)/.4*.88,late)}}
  /* waiting packets at the relay: conceptual, queue length was not recorded per packet */
  const k=this.traffic?Math.round(8*Math.max(0,this.impA-.4)/.6):0;for(let i=0;i<8;i++){if(i<k){o.position.copy(N.R);o.position.y+=this.nr*(2.7+i*.8);o.rotation.set(0,0,0);o.scale.setScalar(1);o.updateMatrix();this.pk.setMatrixAt(j,o.matrix);c.setHex(late);this.pk.setColorAt(j,c);j++}else none()}
  for(let i=0;i<n;i++){if(this.traffic&&this.other&&N.X&&i<6)put(N.X,N.Y,.06+((t*.4+i/6)%1)*.88,lost,.85);else none()}
  while(j<this.np*3+8)none();this.pk.instanceMatrix.needsUpdate=true;if(this.pk.instanceColor)this.pk.instanceColor.needsUpdate=true}
 render(t){if(!this.ok||!this.root)return;if(this.o.enabled)this.o.update();this.cam.lookAt(0,this.cy,0);this.packets(t);this.r.render(this.s,this.cam);
  if(this.labels){const v=new T.Vector3(),[ox,oy]=this.shift||[0,0];for(const[e,p,c,f]of this.L){v.copy(p).add(this.root.position).project(this.cam);const x=(v.x+1)/2*this.w,y=(1-v.y)/2*this.h;if(f)f(e);e.style.transform=c==='nd'?`translate(${x}px,${y}px) translate(22px,-44px)`:`translate(${x}px,${y}px) translate(-50%,24px)`}}}
 /* plan view when WebGL is missing */
 draw2d(){const c=this.cv,S=this.data;if(!S||!c)return;const g=c.g;c.fit();c.clear();const[W,H]=S.size,wd=this.shift?this.w*.5:this.w,x0=this.shift?this.w*.5:0,k=Math.min(wd*.84/W,this.h*.74/H),X=x=>x0+wd/2+(x-W/2)*k,Y=y=>this.h/2-(y-H/2)*k;
  const ln=(L,col,w)=>{g.strokeStyle=col;g.lineWidth=w;for(const[,,p]of L){if(p.every(q=>Math.abs(q[2]-p[0][2])<.01))continue;g.beginPath();g.moveTo(X(p[0][0]),Y(p[0][1]));g.lineTo(X(p[1][0]),Y(p[1][1]));g.stroke()}};
  if(S.ref){ln(S.ref,D.C.mut,4);if(this.obs)ln(S.imp,D.C.late,10)}else{g.strokeStyle=D.C.mut;g.lineWidth=4;g.strokeRect(X(0),Y(H),W*k,H*k)}
  const L=(a,b,col)=>{if(!S.nodes[a]||!S.nodes[b])return;g.strokeStyle=col;g.lineWidth=5;g.setLineDash([14,10]);g.beginPath();g.moveTo(X(S.nodes[a][0]),Y(S.nodes[a][1]));g.lineTo(X(S.nodes[b][0]),Y(S.nodes[b][1]));g.stroke();g.setLineDash([])};L('S','R',D.C.ok);L('R','D',this.obs?D.C.late:D.C.ok);if(this.other)L('X','Y',D.C.lost);
  for(const n of['S','R','D','X','Y']){const p=S.nodes[n];if(!p)continue;g.fillStyle='#'+COL[n].toString(16).padStart(6,'0');g.beginPath();g.arc(X(p[0]),Y(p[1]),14,0,7);g.fill();D.text(g,(S.names&&S.names[n])||n,X(p[0])+20,Y(p[1])-16,{size:30,color:D.C.ink,weight:700})}
  if(!this.shift)D.text(g,'Plan view (3D is not available here)',20,this.h-16,{size:26})}
}
/* ---------- illustrative factory: an example of use, not a simulated scene ---------- */
D.FACTORY={size:[22,13,5],names:{S:'Camera',R:'Wireless relay',D:'Control room'},nodes:{S:[3.2,9.6,3.0],R:[10.6,3.4,3.2],D:[18.2,9.2,2.6]},dir:[-.34,.60,.86],zoom:.86,
 build(v,G,{T,P,box,std,tex,add}){
  const fl=add(box(22,.2,13),std({map:tex('concrete'),color:0xc9ccd2,roughness:.55}));fl.position.copy(P([11,6.5,-.1]));
  const B=(x,y,z,w,d,h,m)=>{const o=add(box(w,h,d),m);o.position.copy(P([x,y,z+h/2]));return o};
  const wall=std({map:tex('ribs'),metalness:.35,roughness:.6}),steel=std({color:0xaab4c0,metalness:.8,roughness:.35}),body=std({color:0x3f6f8f,roughness:.5,metalness:.2}),dark=std({color:0x2a3443,roughness:.7}),yel=std({color:0xe2a42a,roughness:.6}),cb=std({color:0xb98b5a,roughness:.9});
  B(11,12.95,0,22,.12,2.6,wall);B(.05,6.5,0,.12,13,1.3,wall);
  for(const y of[1.2,5.6])B(8.5,y,0,17,.09,.012,yel);
  const scr=new T.MeshBasicMaterial({color:0x56d6b4});this.belt=[];
  for(const x of[5.6,9.3,13]){B(x,10.9,0,2.2,1.8,1.9,body);B(x,10.0,.9,1.3,.06,.6,dark);const s=new T.Mesh(new T.BoxGeometry(.7,.36,.04),scr);s.position.copy(P([x-.2,9.95,1.25]));G.add(s);B(x+.8,10.9,1.9,.16,.16,.5,yel)}
  B(8.6,8.0,.55,11.4,1.0,.14,dark);for(let x=3.3;x<14.4;x+=2.7)for(const y of[7.6,8.4])B(x,y,0,.12,.12,.55,steel);
  for(let i=0;i<6;i++){const o=B(3.4+i*1.9,8,.69,.7,.7,.5,cb);this.belt.push(o)}
  /* control room */
  const gl=std({color:0x9fd4ea,transparent:true,opacity:.22,roughness:.1,depthWrite:false});B(18.6,7.4,0,5.4,.06,2.4,gl);B(15.9,9.9,0,.06,5,2.4,gl);B(18.6,7.4,2.4,5.5,.12,.1,steel);B(15.9,9.9,2.4,.12,5,.1,steel);
  B(18.8,11.4,0,3.4,.8,.74,dark);this.scr=[];for(let i=0;i<3;i++){const m=new T.MeshBasicMaterial({color:0x2d7f78}),s=new T.Mesh(new T.BoxGeometry(1.0,.62,.05),m);s.position.copy(P([17.7+i*1.1,11.7,1.2]));G.add(s);this.scr.push(m)}
  /* camera housing at S, column at R */
  B(10.6,3.4,0,.34,.34,2.9,steel);
  /* stacked pallets that move into the R-D path */
  const I=this.I=new T.Group();const pm=std({color:0xffc861,roughness:.6,emissive:0x5a3800,emissiveIntensity:.4});for(let a=0;a<2;a++)for(let b=0;b<2;b++)for(let c=0;c<3;c++){const o=new T.Mesh(box(.98,.98,.98),pm);o.position.set(a*1.02-.51,.6+c*1.02,b*1.02-.51);o.castShadow=true;I.add(o)}
  const base=new T.Mesh(box(2.2,.14,2.2),dark);base.position.y=.07;I.add(base);G.add(I);v.imp=null;v.move=null},
 move(a,v){if(this.I){const k=D.ease(a);this.I.position.set(D.lerp(14.4,14.2,k),0,-D.lerp(1.4,6.2,k))}if(this.scr)this.scr.forEach((m,i)=>m.color.setHex(a>.6&&i!==1?0xb9741a:0x2d7f78))},
 tick(t){if(this.belt)this.belt.forEach((o,i)=>o.position.x=3.2+((t*.55+i*1.9)%11.2))}};
D.FACTORY.move=D.FACTORY.move.bind(D.FACTORY);D.FACTORY.tick=D.FACTORY.tick.bind(D.FACTORY);D.FACTORY.build=D.FACTORY.build.bind(D.FACTORY);
D.view=new View();
/* fields shared by slides that show the 3D view */
D.gl=(o)=>Object.assign({gl:true,still(){},resize(){if(D.view.host&&this.el.contains(D.view.host))D.view.fit()},leave(){D.view.unmount();if(this.bye)this.bye()},snap(){this.enter();D.view.skip();if(D.view.ok)D.view.render(1);D.view.unmount()}},o);
})();
