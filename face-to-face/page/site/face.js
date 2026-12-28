// A photographic face on a fine mesh. Everything is measured in units of the distance between the eyes.
window.Face=(()=>{
const D=window.PEOPLE,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x,ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},mix=(a,b,t)=>a+(b-a)*t;
const UP=[61,185,40,39,37,0,267,269,270,409,291],UPI=[78,191,80,81,82,13,312,311,310,415,308],LO=[146,91,181,84,17,314,405,321,375],LOI=[95,88,178,87,14,317,402,318,324];
const EYE=[[[33,246,161,160,159,158,157,173,133],[33,7,163,144,145,153,154,155,133]],[[362,398,384,385,386,387,388,466,263],[362,382,381,380,374,373,390,249,263]]];
// shared topology: the face mesh split once more, then rings running out to the edge of the picture
const base=468,tri=[],split=new Map(),par=[];{const mid=(a,b)=>{const k=a<b?a*1000+b:b*1000+a;if(!split.has(k)){split.set(k,base+par.length);par.push([a,b])}return split.get(k)};
 for(let i=0;i<D.tri.length;i+=3){const[a,b,c]=[D.tri[i],D.tri[i+1],D.tri[i+2]],x=mid(a,b),y=mid(b,c),z=mid(c,a);tri.push(a,x,z,x,b,y,z,y,c,x,y,z)}}
const NF=base+par.length,OV=[];D.oval.forEach((v,i)=>{const n=D.oval[(i+1)%D.oval.length],k=v<n?v*1000+n:n*1000+v;OV.push(v);if(split.has(k))OV.push(split.get(k));else{split.set(k,-1);OV.push(v)}});
const RT=[.05,.11,.18,.27,.37,.49,.63,.8,1],NO=OV.length,NV=NF+RT.length*NO,ringAt=(r,i)=>r<0?OV[i%NO]:NF+r*NO+i%NO;
for(let r=0;r<RT.length;r++)for(let i=0;i<NO;i++){const a=ringAt(r-1,i),b=ringAt(r-1,i+1),c=ringAt(r,i),d=ringAt(r,i+1);tri.push(a,b,c,b,d,c)}
// which lip a point belongs to: +1 upper, -1 lower, 0 corner or neither
const lab=new Int8Array(NF);for(const i of[...UP.slice(1,-1),...UPI.slice(1,-1)])lab[i]=1;for(const i of[...LO,...LOI])lab[i]=-1;const lipSet=new Set([...UP,...UPI,...LO,...LOI]),onLip=new Uint8Array(NF);for(const i of lipSet)onLip[i]=1;
par.forEach(([a,b],i)=>{if(onLip[a]&&onLip[b]){onLip[base+i]=1;lab[base+i]=Math.sign(lab[a]+lab[b])}});
const eyeLab=new Int8Array(NF);EYE.forEach(([u,l])=>{u.slice(1,-1).forEach(i=>eyeLab[i]=1);l.slice(1,-1).forEach(i=>eyeLab[i]=-1);const s=new Set([...u,...l]);par.forEach(([a,b],i)=>{if(s.has(a)&&s.has(b))eyeLab[base+i]=Math.sign(eyeLab[a]+eyeLab[b])})});

function person(p){ // image pixels -> local units with the head upright
 const P=new Float32Array(478*3);for(let i=0;i<P.length;i++)P[i]=p.pts[i]/8;const m=ix=>[0,1].map(k=>ix.reduce((s,i)=>s+P[i*3+k],0)/ix.length);
 const L=m([33,133]),R=m([263,362]),dx=R[0]-L[0],dy=R[1]-L[1],I=Math.hypot(dx,dy),c=dx/I,s=dy/I,ox=(L[0]+R[0])/2,oy=(L[1]+R[1])/2,z0=(P[33*3+2]+P[263*3+2])/2;
 const loc=(x,y)=>[((x-ox)*c+(y-oy)*s)/I,(-(x-ox)*s+(y-oy)*c)/I],Q=new Float32Array(478*3);for(let i=0;i<478;i++){const[a,b]=loc(P[i*3],P[i*3+1]);Q[i*3]=a;Q[i*3+1]=b;Q[i*3+2]=(P[i*3+2]-z0)/I}
 return{p,P,Q,I,loc,un:(a,b)=>[ox+(a*c-b*s)*I,oy+(a*s+b*c)*I]}}

// Reshape the resting face. Each amount runs from -1 to 1.
function shape(q,s){const v=k=>cl(+s[k]||0,-1,1);if(!Object.values(s).some(x=>+x))return;
 const P=i=>[q[i*3],q[i*3+1]],chin=P(152),top=P(10),nose=P(1),br=P(168),ml=P(61),mr=P(291),li=P(13),lo=P(14),al=P(129),ar=P(358),nx=(al[0]+ar[0])/2,mx=(ml[0]+mr[0])/2,ey=[[33,133,159,145],[263,362,386,374]].map(e=>{const p=e.map(P);return[(p[0][0]+p[1][0])/2,(p[2][1]+p[3][1])/2]}),g=(x,s)=>Math.exp(-((x/s)**2));
 for(let i=0;i<NF;i++){let x=q[i*3],y=q[i*3+1],z=q[i*3+2],dx=0,dy=0,dz=0;const cheek=ss(-.1,.75,y)*(1-ss(chin[1]-.1,chin[1]+.35,y)*.3),jaw=ss(nose[1],chin[1]-.15,y),side=ss(.25,.75,Math.abs(x-nx));
  dx+=(x-nx)*(v('weight')*.17*cheek*side+v('jaw')*.21*jaw*side+v('width')*.09);dy+=v('weight')*.05*jaw*ss(.8,0,Math.abs(x-nx));dz-=v('weight')*.05*cheek*side;
  dy+=v('chin')*.16*ss(lo[1]+.03,chin[1],y);dy+=v('brow')*-.10*g(y-(br[1]-.18),.17)*g(x-nx,1.1);
  const nw=g(y-al[1]+.06,.24)*g(x-nx,.34);dx+=(x-nx)*v('nose')*.46*nw;const nl=ss(br[1]+.1,al[1],y)*(1-ss(al[1]+.02,li[1]-.02,y))*g(x-nx,.36);dy+=v('noseLen')*.13*nl;
  const lp=g((x-mx)/(mr[0]-ml[0])*2,.95),c=(li[1]+lo[1])/2;if(y<c)dy-=v('lips')*.078*lp*ss(0,.07,c-y)*(1-ss(.10,.27,c-y));else dy+=v('lips')*.092*lp*ss(0,.07,y-c)*(1-ss(.13,.32,y-c));
  dx+=(x-mx)*v('mouth')*.24*g(y-c,.24)*ss(1.6,.6,Math.abs(x-mx)/(mr[0]-mx));
  for(const e of ey){const w=g(x-e[0],.36)*g(y-e[1],.25);dx+=(x-e[0])*v('eyes')*.23*w;dy+=(y-e[1])*v('eyes')*.36*w;dx+=Math.sign(e[0]-nx)*v('apart')*.055*g(x-e[0],.42)*g(y-e[1],.35)}
  q[i*3]=x+dx;q[i*3+1]=y+dy;q[i*3+2]=z+dz}}
// Build the resting face: person A, with the features of person B mixed in by k
// How much each point belongs to the eyes, brows, nose and mouth; whatever is left is the face itself
const PARTS=['eyes','brows','nose','mouth'];
function zones(Q){const m=ix=>[0,1].map(j=>ix.reduce((s,i)=>s+Q[i*3+j],0)/ix.length),ey=[m([33,133,159,145]),m([263,362,386,374])],br=[m([107,105,70,52]),m([336,334,300,282])],n0=m([168]),al=m([129,358]),mo=m([61,291,13,14]),mw=Math.abs(Q[291*3]-Q[61*3])/2,B=(x,y,c,sx,sy)=>Math.exp(-(((x-c[0])/sx)**4)-(((y-c[1])/sy)**4)),out=PARTS.map(()=>new Float32Array(NF));
 for(let i=0;i<NF;i++){const g=k=>i<base?Q[i*3+k]:(Q[par[i-base][0]*3+k]+Q[par[i-base][1]*3+k])/2,x=g(0),y=g(1),e=Math.max(...ey.map(c=>B(x,y,[c[0],c[1]+.03],.40,.23))),b=Math.max(...br.map(c=>B(x,y,c,.42,.15))),nh=(al[1]-n0[1])/2,t=ss(n0[1],al[1],y),n=B(x,y,[al[0],n0[1]+nh+.06],mix(.13,.34,t),nh+.12),q=B(x,y,[mo[0],mo[1]+.02],mw*1.38,.27);
  const l=[e*(1-.9*n),b*(1-.6*e),n*(1-.95*q),q],s=Math.max(1,l[0]+l[1]+l[2]+l[3]);l.forEach((v,j)=>out[j][i]=v/s)}return out}
function build(a,b,k,sh={},pt_=null){
 const A=person(a),B=b?person(b):A,rest=new Float32Array(NV*3),uvA=new Float32Array(NV*2),uvB=new Float32Array(NV*2),mask=new Float32Array(NV);
 const Ap=[],Bp=[];for(let i=0;i<NF;i++){const g=(M,k)=>{if(i<base)return M[i*3+k];const[x,y]=par[i-base];return(M[x*3+k]+M[y*3+k])/2};
  uvA[i*2]=g(A.P,0)/a.w;uvA[i*2+1]=g(A.P,1)/a.h;uvB[i*2]=g(B.P,0)/B.p.w;uvB[i*2+1]=g(B.P,1)/B.p.h;for(let j=0;j<3;j++)rest[i*3+j]=mix(g(A.Q,j),g(B.Q,j),k);mask[i]=1;Ap.push([g(A.Q,0),g(A.Q,1),g(A.Q,2)])}
 // features taken from other people: their real shape, eased into this face
 let Z=null;const src={};if(pt_){Z=zones(A.Q);const F=pt_.face?person(pt_.face):null;if(F)for(let i=0;i<NF;i++)for(let j=0;j<3;j++)rest[i*3+j]=i<base?F.Q[i*3+j]:(F.Q[par[i-base][0]*3+j]+F.Q[par[i-base][1]*3+j])/2;
  PARTS.forEach((p,z)=>{if(!pt_[p])return;const M=src[p]=person(pt_[p]),g=(i,j)=>i<base?M.Q[i*3+j]:(M.Q[par[i-base][0]*3+j]+M.Q[par[i-base][1]*3+j])/2;
   // line the feature up with where it sits on this face
   const an={eyes:[33,133,263,362],brows:[105,334,107,336],nose:[168,129,358],mouth:[61,291]}[p],of=[0,1,2].map(j=>an.reduce((s,i)=>s+rest[i*3+j]-M.Q[i*3+j],0)/an.length*(p=='eyes'?0:.75));
   for(let i=0;i<NF;i++){const w=Z[z][i];if(w>.002)for(let j=0;j<3;j++)rest[i*3+j]=mix(rest[i*3+j],g(i,j)+of[j],w)}});if(F)src.face=F}
 shape(rest,sh);
 for(const i of OV)mask[i]=0;
 const inn=new Set(OV);for(let i=0;i<tri.length;i+=3){const t=[tri[i],tri[i+1],tri[i+2]];if(t.some(v=>inn.has(v)))for(const v of t)if(v<NF&&mask[v]==1)mask[v]=.45}
 const cx=(A.P[10*3]+A.P[152*3])/2,cy=(A.P[10*3+1]+A.P[152*3+1])/2;
 const far=new Float32Array(NV); // distance outside the face, in units
 for(let i=0;i<NO;i++){const v=OV[i],x=uvA[v*2]*a.w,y=uvA[v*2+1]*a.h,dx=x-cx,dy=y-cy,t=Math.min(dx>0?(a.w-x)/dx:dx<0?-x/dx:1e9,dy>0?(a.h-y)/dy:dy<0?-y/dy:1e9),dl=[rest[v*3]-Ap[v][0],rest[v*3+1]-Ap[v][1]];
  for(let r=0;r<RT.length;r++){const n=NF+r*NO+i,X=x+dx*t*RT[r],Y=y+dy*t*RT[r],[lx,ly]=A.loc(X,Y),d=Math.hypot(X-x,Y-y)/A.I,f=Math.exp(-d*d*2.2)*(1-RT[r]**4);uvA[n*2]=X/a.w;uvA[n*2+1]=Y/a.h;uvB[n*2]=uvB[v*2];uvB[n*2+1]=uvB[v*2+1];rest[n*3]=lx+dl[0]*f;rest[n*3+1]=ly+dl[1]*f;rest[n*3+2]=mix(rest[v*3+2],1.15,ss(0,.7,d));far[n]=d;mask[n]=0}}
 // curves used by the muscles
 const pt=i=>[rest[i*3],rest[i*3+1]],mean=ix=>[0,1].map(j=>ix.reduce((s,i)=>s+rest[i*3+j],0)/ix.length);
 const curve=ix=>{const q=ix.map(pt).sort((a,b)=>a[0]-b[0]);return x=>{if(x<=q[0][0])return q[0][1];for(let i=1;i<q.length;i++)if(x<=q[i][0])return mix(q[i-1][1],q[i][1],(x-q[i-1][0])/(q[i][0]-q[i-1][0]||1));return q[q.length-1][1]}};
 const eyes=EYE.map(([u,l],i)=>{const U=curve(u),L=curve(l),x0=Math.min(pt(u[0])[0],pt(u[8])[0]),x1=Math.max(pt(u[0])[0],pt(u[8])[0]),mx=(x0+x1)/2;return{U,L,x0,x1,mx,h:L(mx)-U(mx),e:((pt_&&pt_.eyes)||(pt_&&pt_.face)||a).eyes[i],top:U(mx),bot:L(mx),c:mean([...u,...l]),Z:mean2(u,l)}});
 function mean2(u,l){return[...u,...l].reduce((s,i)=>s+rest[i*3+2],0)/18}
 const cL=pt(61),cR=pt(291),lipU=curve([61,...UPI.slice(1,-1),291]),lipL=curve([61,...LOI,291]),chin=pt(152),alar=[pt(129),pt(358)];
 const brow=[[mean([107,55]),mean([105,52,63]),mean([70,46])],[mean([336,285]),mean([334,282,293]),mean([300,276])]],cheek=[pt(205),pt(425)],nose=pt(1),mid=pt(13);
 const uvOf=M=>{const u=new Float32Array(NF*2);for(let i=0;i<NF;i++)for(let j=0;j<2;j++)u[i*2+j]=(i<base?M.P[i*3+j]:(M.P[par[i-base][0]*3+j]+M.P[par[i-base][1]*3+j])/2)/(j?M.p.h:M.p.w);return u};
 // how far each point is inside the edge of the face, so a new face fades in over a wide band
 const edge=new Float32Array(NF);if(pt_){const O=OV.map(i=>i<base?[A.Q[i*3],A.Q[i*3+1]]:[(A.Q[par[i-base][0]*3]+A.Q[par[i-base][1]*3])/2,(A.Q[par[i-base][0]*3+1]+A.Q[par[i-base][1]*3+1])/2]);for(let i=0;i<NF;i++){const x=Ap[i][0],y=Ap[i][1];let d=9;for(const o of O)d=Math.min(d,Math.hypot(x-o[0],y-o[1]));edge[i]=mask[i]?ss(.03,y<-.35?.42:.24,d):0}}
 const geo={edge,AE:src.eyes||src.face||A,Z,src,uvOf,pt_,A,B,a,b,k,rest,uvA,uvB,mask,far,eyes,cL,cR,lipU,lipL,chin,alar,brow,cheek,nose,mid,pos:new Float32Array(NV*3),ex:new Float32Array(NV*2)};
 // per-point constants
 const W=geo.w=[];const G=(x,y,c,sx,sy)=>Math.exp(-(((x-c[0])/sx)**2)-(((y-c[1])/sy)**2));
 for(let i=0;i<NV;i++){const x=rest[i*3],y=rest[i*3+1],fade=i<NF?1:Math.exp(-((far[i]/.42)**2)),w={fade};
  const lid=eyes.map((e,j)=>{const q=(x-e.x0)/(e.x1-e.x0);if(q<=-.12||q>=1.12)return null;const xx=cl(x,e.x0,e.x1),yu=e.U(xx),yl=e.L(xx),el=i<NF?eyeLab[i]:0,up=el?el>0:y<(yu+yl)/2,edge=ss(-.12,.06,q)*ss(1.12,.94,q);return up?[1,(yl-yu)*edge*(1-ss(0,.30,yu-y)),edge*(1-ss(0,.26,yu-y))]:[-1,(yl-yu)*edge*(1-ss(0,.30,y-yl)),edge*(1-ss(0,.26,y-yl))]});w.lid=lid[0]||lid[1]&&lid[1];if(lid[0]&&lid[1])w.lid=x<0?lid[0]:lid[1];
  const eT=Math.min(...eyes.map(e=>e.top)),guard=ss(eT+.03,eT-.17,y);
  w.brow=[0,1].reduce((s,j)=>s+Math.max(G(x,y,brow[j][0],.27,.27),G(x,y,brow[j][1],.30,.27),.8*G(x,y,brow[j][2],.25,.26)),0)*guard;
  w.inb=[0,1].map(j=>G(x,y,brow[j][0],.21,.24)*guard);w.outb=(G(x,y,brow[0][2],.22,.24)+G(x,y,brow[1][2],.22,.24))*guard;
  w.cor=[G(x,y,cL,.26,.23),G(x,y,cR,.26,.23)];w.chk=[G(x,y,cheek[0],.30,.24),G(x,y,cheek[1],.30,.24)];w.ala=[G(x,y,alar[0],.13,.12),G(x,y,alar[1],.13,.12)];
  // jaw
  const hw=(cR[0]-cL[0])/2,mxx=(cR[0]+cL[0])/2,u=(x-mxx)/hw,line=(lipU(cl(x,cL[0],cR[0]))+lipL(cl(x,cL[0],cR[0])))/2,l=i<NF&&onLip[i]?lab[i]:Math.abs(u)<1?(y<line?1:-1):-1,dn=y-line,lipS=Math.pow(Math.max(0,1-(u/.94)**2),.78),off=ss(0,.055,Math.abs(dn));
  const broad=Math.exp(-(((x-mxx)/.78)**4)),low=cl(dn/(chin[1]-line||1),0,1.4);w.jaw=l<0?mix(lipS,broad,ss(.05,.62,low))*(Math.abs(u)<1?1:ss(-.05,.55,low)):0;
  w.lx=(x-mxx)*Math.exp(-((dn/.27)**2))*(1-ss(1.05,2.1,Math.abs(u)));w.dn=dn;w.lipc=Math.exp(-((dn/.15)**2))*Math.max(0,1-(u/1.15)**2);w.upl=l>0?lipS*Math.exp(-(((line-y)/.20)**2)):0;w.off=off;w.lol=l<0&&Math.abs(u)<1?lipS*Math.exp(-((dn/.20)**2)):0;w.seal=i<NF&&onLip[i]&&lab[i]<0&&Math.abs(y-lipL(x))<.012?lipU(x)-y-.012:0;w.lip=Math.abs(u)<1.25?Math.exp(-((dn/.17)**2)):0;w.boss=G(x,y,[chin[0],mix(mid[1],chin[1],.62)],.3,.17);
  if(i>=NF){const down=y>chin[1]-.25,free=down?.02:y<-.3?1.0:.45;w.rig=(1-ss(free,free+(down?1.5:1.25),far[i]))*(1-ss(.72,1,RT[(i-NF)/NO|0]));w.neck=down?1:0}else w.rig=1;W.push(w)}
 return geo}

// Move the face. s holds muscle amounts, pose and gaze.
function pose(g,s){
 const{rest,pos,ex,w:W}=g,eyeShut=[cl(s.shutL),cl(s.shutR)],wide=cl(s.wide,0,1),mcp=Math.max(0,s.mc),mcn=Math.max(0,-s.mc),bp=Math.max(0,s.ba),bn=Math.max(0,-s.ba);
 const cy=Math.cos(s.yaw),sy=Math.sin(s.yaw),cp=Math.cos(s.pitch),sp=Math.sin(s.pitch),cr=Math.cos(s.roll),sr=Math.sin(s.roll),PY=1.55,PZ=.95;
 const rig=g.rig=(x,y,z,r=1)=>{const zz=z-PZ,X=x*cy+zz*sy,Z=zz*cy-x*sy,Y=(y-PY)*cp-Z*sp,Zw=(y-PY)*sp+Z*cp+PZ,f=9/(9+Zw),f0=9/(9+z);return[x+((X*cr-Y*sr)*f+(s.tx||0)-x*f0)*r,y+((X*sr+Y*cr+PY)*f+s.ty-y*f0)*r]};
 for(let i=0;i<NV;i++){const w=W[i];let x=rest[i*3],y=rest[i*3+1],z=rest[i*3+2],dx=0,dy=0,sm=0,sq=0;const F=w.fade;
  if(F>.01){
   dy-=s.br*.125*w.brow;dy-=bp*.105*(w.inb[0]+w.inb[1]);dy+=bp*.035*w.outb;dy+=bn*.085*(w.inb[0]+w.inb[1])-bn*.035*w.outb;dx+=(bn*.05+bp*.018)*(w.inb[0]-w.inb[1]);
   const a=w.cor[0],b=w.cor[1];
   dx+=(b-a)*(mcp*.092-mcn*.014-s.open*.05*(1-mcp)*(1-cl(s.pucker)));dy+=(a+b)*(-mcp*.108+mcn*.075+s.open*.05);dy-=(a-b)*s.smirk*.05;
   dy-=(w.chk[0]+w.chk[1])*(mcp*.078+s.low*.012);dx+=(w.chk[1]-w.chk[0])*mcp*.028;dx+=(w.ala[1]-w.ala[0])*(mcp*.02+bn*.012);dy-=(w.ala[0]+w.ala[1])*(bn*.018+mcp*.012);
   dx+=w.lx*(s.spread*.15*(1-mcp*.5)-s.pucker*.40);dy+=w.lipc*w.dn*s.pucker*.34;const ap=s.open+.5*(Math.max(0,s.up)+s.dn);dy-=w.upl*(s.up*.058+s.pucker*ss(0,.12,ap)*.022);dy+=w.lol*(s.dn*.070*(1-s.tuck)+s.pucker*ss(0,.12,ap)*.026)-w.lol*s.tuck*(.050+.022*w.off);z-=w.lipc*s.pucker*.16;dy+=w.jaw*s.open*.40-w.upl*(s.open*.035+mcp*.055*ss(.02,.16,s.open)-s.press*.026*w.off)+w.seal*(1-ss(0,.10,ap))-w.lol*(s.press*.034*w.off-mcp*.010)-w.boss*(mcn*.035+s.press*.012);dy-=w.lol*mcn*.022*w.off;
   if(w.lid){const e=w.lid,side=x<0?0:1,c=eyeShut[side];if(e[0]>0)dy+=e[1]*c*.93-e[2]*wide*.045*(1-c);else dy-=e[1]*(c*.07+cl(s.low)*.40*(1-c*.6))-e[2]*wide*.012}
   if(s.brow1)dy-=(x<0?-1:1)*s.brow1*.085*w.brow;if(s.puffc){dx+=(w.chk[1]-w.chk[0])*s.puffc*.10;dy+=(w.chk[0]+w.chk[1])*s.puffc*.02;z-=(w.chk[0]+w.chk[1])*s.puffc*.10}if(s.scr){dy-=(w.ala[0]+w.ala[1])*s.scr*.050;dy+=(w.inb[0]+w.inb[1])*s.scr*.035;dy-=w.upl*s.scr*.030}if(s.jawx)dx+=w.jaw*s.jawx*.10;
   z-=(w.chk[0]+w.chk[1])*mcp*.03;dx*=F;dy*=F}
  x+=dx;y+=dy;const r=w.rig;let q=rig(x,y,z,r);
  if(w.neck){const b=ss(.15,1.1,g.far[i])*(1-ss(.8,1,RT[(i-NF)/NO|0])*0);q[1]-=(s.breath*.012+(s.shrug||0)*.13)*b;q[0]+=(s.tx||0)*.6*b}
  pos[i*3]=q[0];pos[i*3+1]=q[1];pos[i*3+2]=z}
 return pos}
return{PARTS,faceN:par.length?D.tri.length*4:0,tri:new Uint16Array(tri),NV,NF,RT,build,pose,cl,ss,mix,cast:D.cast,mouth:D.mouth}})();
