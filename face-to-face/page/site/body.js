// Whole people. Each movement is a short clip that starts and ends on the same standing pose, so any can follow any other.
// Under every picture frame sit three small masks (hair, skin, clothes); beside each clip is where the lips are in each frame.
window.Body=(cv)=>{const gl=cv.getContext('webgl2',{alpha:true,premultipliedAlpha:true,antialias:false});if(!gl)return null;const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const VS='#version 300 es\nin vec2 p;out vec2 q;void main(){q=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0,1);}';
const FS=`#version 300 es
precision highp float;in vec2 q;out vec4 o;uniform sampler2D A,B,M,R;uniform float mixv,hasR,foot,warm,li,cut;uniform vec4 fr;uniform vec2 bld;uniform float zoomC;
uniform vec4 cH,cS,cC;uniform vec3 aH,aS,aC,tint;uniform vec2 rasp;
uniform vec4 ma,mb;uniform float jaw,rnd,wid,upl,lol,prs,tip,ap; // ma: mouth middle, half width, height ratio; mb: right axis xy, chin distance, on
const float VH=${(640/856).toFixed(6)};
vec3 pic(sampler2D t,vec2 u){u=clamp(u,vec2(.002),vec2(.998));return texture(t,vec2(u.x,u.y*VH)).rgb;}
vec3 msk(sampler2D t,vec2 u){if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return vec3(0);vec2 v=vec2(clamp(u.x,.012,.988)/3.,VH+clamp(u.y,.012,.988)*(1.-VH));return vec3(texture(t,v).r,texture(t,v+vec2(1./3.,0)).r,texture(t,v+vec2(2./3.,0)).r);}
float lum(vec3 c){return dot(c,vec3(.3,.59,.11));}
vec3 roll(vec3 q,float top){float y=lum(q),k=top*.62;float z=y<k?y:k+(top-k)*(1.-exp(-(y-k)/(top-k)));return q*(z/max(y,1e-3));}
vec3 dye(vec3 c,vec4 t,vec3 a){float up=clamp((lum(t.rgb)-lum(a))*2.2,0.,1.),r=max(lum(c),.004)/max(lum(a),.02);r=pow(r,mix(.95,.55,up));vec3 q=roll(t.rgb*r,mix(1.,min(1.,lum(t.rgb)*1.25+.07),up));return mix(q,vec3(lum(q)),.25*smoothstep(1.4,2.4,r));}
vec4 T(float r,vec2 p){p=clamp(p,vec2(.004),vec2(.996));return texture(M,vec2(p.x,(r+p.y)*.25));}
// the person's picture with the lips moved
vec2 lipwarp(vec2 u,out float gap,out vec2 k){gap=0.;k=vec2(9);if(mb.w<.5)return u;vec2 d=(u-ma.xy)*vec2(1.,ma.w),ax=mb.xy,ay=vec2(-ax.y,ax.x);k=vec2(dot(d,ax),dot(d,ay))/ma.z;float x=k.x,y=k.y,ch=mb.z;
 if(abs(x)>2.4||y<-1.2||y>ch+.9)return u;
 float sx=1.+wid*.13-rnd*.30,reach=smoothstep(2.0,.85,abs(x))*smoothstep(1.15,.25,abs(y));float x2=mix(x,x/sx,reach);
 float lip=pow(max(0.,1.-x2*x2/.90),.75),open=jaw*lip,up_=-upl*lip*.13,lo_=open+lol*lip*.13;float y2=y;
 if(y>up_&&y<lo_)gap=smoothstep(0.,.05,min(y-up_,lo_-y))*step(.02,lo_-up_);
 if(y>=lo_){float w=smoothstep(ch+.75,ch*.55,y)*smoothstep(2.1,1.0,abs(x));y2=y-mix(jaw*.92*w,lo_,smoothstep(ch*.8,.0,y-lo_)*step(abs(x2),1.));y2=max(y2,0.);}
 else if(y<=up_)y2=y-up_*smoothstep(-.75,0.,y);
 y2+=prs*.05*sign(y2)*smoothstep(.35,.0,abs(y2))*lip;
 vec2 e=(ax*x2+ay*y2)*ma.z;return ma.xy+e/vec2(1.,ma.w);}
vec3 inside(vec2 k){vec2 p=vec2(k.x,k.y);vec3 c=vec3(.055,.014,.016);float ax=abs(p.x),lowY=jaw*.96+.03;float top=mix(lowY-.24,.10,tip)+.10*p.x*p.x;vec2 tp=vec2(p.x/.72,(p.y-top-.58)/.58);float bd=smoothstep(1.,.9,length(tp));vec3 tc=T(3.,vec2(tp.x*.40+.5,clamp(tp.y*.42+.80,.35,1.))).rgb*.85;c=mix(c,tc,bd);
 {vec4 t=T(2.,vec2(p.x/.72/2.8+.5,(lowY+.62-p.y)/.80));c=mix(c,t.rgb*.55*(1.-.7*smoothstep(.25,.95,ax)),t.a*smoothstep(.98,.9,ax/.98));}
 {float y=p.y-.135+.05*p.x*p.x;vec2 z=vec2(p.x/2.8+.5,.852+y*1.034);vec4 t=T(2.,z);c=mix(c,t.rgb*.84*(1.-.75*smoothstep(.3,1.,ax)),t.a*step(z.y,.995));}return c;}
vec3 look(sampler2D t,vec2 u,vec2 s,float g,vec2 k,out float al){vec3 c=pic(t,s),m=smoothstep(.12,.82,msk(t,s));
 if(cC.a>0.)c=mix(c,dye(c,cC,aC),m.b);if(cS.a>0.){float up=clamp((lum(cS.rgb)-lum(aS))*2.4,0.,1.);vec3 S=cS.rgb*min(1.,(lum(aS)+.24)/max(lum(cS.rgb),.05)),r=c/max(aS,vec3(.05));float y=max(lum(r),.004);c=mix(c,min(roll(S*mix(r/y,vec3(1),.72*up)*pow(y,mix(1.,.62,up)),mix(1.,min(.93,lum(S)*1.32+.05),up)),vec3(1)),m.g*(1.-m.r));}if(cH.a>0.)c=mix(c,dye(c,cH,aH),m.r);
 if(g>0.)c=mix(c,inside(k),g);al=clamp(max(m.r,max(m.g,m.b)),0.,1.);return c;}
void main(){vec2 u=(q-fr.zw)/fr.xy; // place in the clip
 // build widens the body and leaves the head nearly alone; height scales from the feet
 float bw=mix(1.+(bld.x-1.)*.45,bld.x,smoothstep(.20,.36,u.y));vec2 b=vec2((u.x-.5)/bw+.5,1.-(1.-u.y)/bld.y);
 float g;vec2 k;vec2 s=lipwarp(b,g,k);float a1,a0;vec3 c=look(A,b,s,g,k,a1);
 if(mixv<1.){float g0=0.;vec3 c0=look(B,b,s,g,k,a0);c=mix(c0,c,mixv);a1=mix(a0,a1,mixv);}
 vec3 me=c;vec3 wall;if(hasR>.5){vec2 r=q-.5;float w=rasp.x/rasp.y;if(w>1.)r.y/=w;else r.x*=w;wall=textureLod(R,r+.5,1.2).rgb;c=mix(wall,c*mix(vec3(1),tint,.5),a1);}
 else{ // the studio wall carries on past the edge of the clip
  vec2 e=max(-u,u-1.);float d=max(max(e.x,e.y),0.);if(d>0.){vec3 z=vec3(0);for(int i=0;i<6;i++)z+=pic(A,vec2(u.x<.5?.012+.01*float(i):.988-.01*float(i),clamp(u.y,.02,.98)+(float(i)-2.5)*.02));c=mix(c,z/6.,smoothstep(0.,.012,d));}
  if(b.y<0.)c=pic(A,vec2(b.x,.004));}
 if(cut>.5)c=me;c*=vec3(1.+warm*.05,1.,1.-warm*.05)*(1.+li*.08);c*=mix(.10,1.,smoothstep(foot-.02,foot+.20,1.-q.y));o=cut>.5?vec4(c*a1,a1):vec4(c,1);}`;
const P=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,FS]]){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))console.log('ERROR',gl.getShaderInfoLog(x));gl.attachShader(P,x)}gl.bindAttribLocation(P,0,'p');gl.linkProgram(P);gl.useProgram(P);
const U={};for(let i=0,n=gl.getProgramParameter(P,gl.ACTIVE_UNIFORMS);i<n;i++){const k=gl.getActiveUniform(P,i).name;U[k]=gl.getUniformLocation(P,k)}const f=(n,...v)=>U[n]&&gl['uniform'+v.length+'f'](U[n],...v);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
const tex=['A','B','M','R'].map((n,i)=>{const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));for(const w of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,w,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);if(U[n])gl.uniform1i(U[n],i);return t});
const put=(i,s,mip)=>{gl.activeTexture(gl.TEXTURE0+i);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,s);if(mip){gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)}};
const img=s=>new Promise((r,j)=>{const i=new Image;i.onload=()=>r(i);i.onerror=j;i.src=s});
let who=null,vids={},cur=null,prev=null,mixAt=0,q=[],col={},avg=[[.2,.2,.2],[.6,.45,.35],[.3,.3,.3]],bld=[1,1],room=0,rasp=[1,1],mouthIn=false,fxs=.5,fys=.2;
// The clips, fetched whole into memory where a page asks for it (an app that serves its own files can't seek in them), and at most MAX of them open at a time
const EXT=window.BODYEXT||'.mp4',MAX=8,isP=k=>/^press\d/.test(k),shut=v=>{v.gone=true;v.pause();v.removeAttribute('src');v.load();if(v.blob){URL.revokeObjectURL(v.blob);v.blob=null}},drop=k=>{const v=vids[k];delete vids[k];if(v)shut(v)},
 // where the fingertip lands in each press clip: x, y of the picture, seconds, and when the arm sets off
 HAND={press1:[.13,.19,2.3,.3],press2:[.10,.41,2.3,.3],press3:[.13,.62,2.3,.3]},hand=k=>who&&who.clips[k]&&who.clips[k].h||HAND[k],cueOf=k=>isP(k)?hand(k)[3]:0;
const trim=()=>{const busy=new Set(['idle',cur&&cur.k,prev&&prev.k,tap&&tap.k,...q]);let l=Object.keys(vids).filter(k=>!busy.has(k)).sort((a,b)=>isP(a)-isP(b)||vids[a].used-vids[b].used);for(let n=Object.keys(vids).length;n>MAX&&l.length;n--)drop(l.shift())};
const load=k=>{if(!who||!who.clips[k])return null;if(vids[k]){vids[k].used=performance.now();return vids[k]}const v=document.createElement('video');v.muted=true;v.playsInline=true;v.setAttribute('playsinline','');v.preload='auto';v.k=k;v.used=performance.now();const url='b/'+who.id+'/'+k+EXT,plain=()=>{if(v.gone||v.direct)return;v.direct=true;v.src=url;v.load()};
 const cue=cueOf(k);if(cue)v.addEventListener('loadeddata',()=>{if(v.paused)v.currentTime=cue},{once:true});
 if(window.BODYBLOB){v.addEventListener('error',()=>{if(v.blob){URL.revokeObjectURL(v.blob);v.blob=null}plain()});fetch(url).then(a=>{if(!a.ok)throw Error(a.status);return a.arrayBuffer()}).then(b=>{if(v.gone)return;v.src=v.blob=URL.createObjectURL(new Blob([b],{type:EXT=='.webm'?'video/webm':'video/mp4'}));v.load()}).catch(plain)}else plain();
 vids[k]=v;trim();return v};
const ready=v=>v&&v.readyState>=2;
// average colours once per person, for recolouring
const measure=v=>{const z=document.createElement('canvas');z.width=120;z.height=214;const x=z.getContext('2d',{willReadFrequently:true});x.drawImage(v,0,0,120,214);const d=x.getImageData(0,0,120,214).data;avg=[0,1,2].map(c=>{const s=[0,0,0];let n=1e-3;for(let y=0;y<160;y+=2)for(let i=0;i<120;i+=2){const m=((160+(y/160*54|0))*120+c*40+(i/3|0))*4;if(d[m]>205){const p=(y*120+i)*4;n++;for(let j=0;j<3;j++)s[j]+=d[p+j]/255}}return n<6?avg[c]:s.map(t=>t/n)})};
const go=(k,rate=1)=>{const v=load(k);if(!v)return false;const from=cueOf(k),again=cur===v;if(again){if(ready(v))put(1,v);prev={still:true,readyState:4}}else{prev=cur;cur=v}
 if(again||Math.abs(v.currentTime-from)>.03)try{v.currentTime=from}catch{}v.loop=false;v.playbackRate=rate;v.play().catch(()=>{});mixAt=performance.now();goAt=mixAt;if(prev&&!prev.still){const o=prev;setTimeout(()=>{if(cur!==o&&!o.gone){o.pause();try{o.currentTime=cueOf(o.k)}catch{}}},320)}return true};
// ---- Reaching for something on the screen. stage: where the page wants the person ({top,bottom,foot,x} in page pixels); tap: the reach under way ----
let stage=null,tap=null,goAt=0,cam=0,camZ=0,lastD=0,FR=null;
const endTap=()=>{const t=tap;if(t&&!t.done){t.done=true;t.cb()}};
// how big the person stands and where, in page pixels: head under the top buttons, the outstretched hand on the screen, the lowest hand above the controls
const place=(W,H)=>{const ar=480/640;if(!stage||!who){const h=Math.min(H,1.32*W/ar);return{h,w:h*ar,x:W/2-h*ar/2,y:H-h}}
 const t=(who.clips.idle||Object.values(who.clips)[0]).t[0],up=y=>1-(1-y)*bld[1],eye=(t[11]+t[13])/2,head=up(Math.max(0,eye-(t[7]-eye)*1.05)),P=['press1','press2','press3'].map(hand),lo=up(Math.max(...P.map(p=>p[1]))),hx=Math.min(...P.map(p=>.5+(p[0]-.5)*bld[0]));
 const h=Math.max(H*.3,Math.min(1.32*W/ar,(stage.bottom-stage.top)/Math.max(.2,lo-head),(W*.6-stage.x)/(ar*Math.max(.1,.5-hx)),W*.4/(ar*.17))),w=h*ar,mid=Math.min(W*.6,Math.max(W/2,stage.x+(.5-hx)*w));
 let y=stage.top-head*h;if(y+h<stage.foot+10)y=Math.min(stage.foot+10-h,Math.max(y,stage.bottom-lo*h));return{h,w,x:mid-w/2,y,head}};
// a point of the clip, on the page
const at=(x,y,R)=>{const u=1-(1-y)*bld[1],a=cl((u-.20)/.16),s=a*a*(3-2*a),k=1+(bld[0]-1)*.45,b=k+(bld[0]-k)*s;return[R.x+((x-.5)*b+.5)*R.w,R.y+u*R.h]};
let nth=0;async function set(w){const me=++nth;endTap();tap=null;who=w;for(const k in vids)drop(k);cur=prev=null;q=[];if(!mouthIn){put(2,await img(PEOPLE.mouth));mouthIn=true}const v=load('idle');await new Promise((r,j)=>{if(ready(v))return r();const t=setTimeout(()=>j(Error('slow')),25000);v.addEventListener('loadeddata',()=>{clearTimeout(t);clearInterval(g);r()},{once:true});v.addEventListener('error',()=>{if(v.direct&&!v.blob&&v.error){clearTimeout(t);clearInterval(g);j(Error('clip'))}});const g=setInterval(()=>{if(me!=nth){clearInterval(g);clearTimeout(t);r()}},200)});if(me!=nth)return;measure(v);go('idle');cur.filler=true}
const hex=h=>{const m=/^#?([0-9a-f]{6})$/i.exec(h||'');return m?[0,2,4].map(i=>parseInt(m[1].slice(i,i+2),16)/255).concat(1):[0,0,0,0]};
// what to do once the current movement is done
let filler=()=>'idle';
function draw(s){if(!who||!cur)return;const d=Math.min(devicePixelRatio||1,2),W=cv.clientWidth,H=cv.clientHeight,w=Math.round(W*d),h=Math.round(H*d);if(!w||!h)return;if(cv.width!=w||cv.height!=h){cv.width=w;cv.height=h}gl.viewport(0,0,w,h);
 const now=performance.now(),dt=Math.min(.1,(now-lastD)/1000);lastD=now;
 // a reach doesn't wait for the clip that is playing
 if(tap&&!tap.on&&ready(load(tap.k))&&!vids[tap.k].seeking){tap.on=true;go(tap.k,tap.rate);cur.filler=false}
 if(tap&&tap.on){if(cur.k!=tap.k){endTap();tap=null}else if(!tap.done&&cur.currentTime>=tap.h[2]-.03){tap.hitAt=now;endTap();cur.playbackRate=1}}
 const reaching=tap&&(!tap.done||now-tap.hitAt<350)&&(tap.on||now-tap.t0<2500);cam+=((reaching?1:0)-cam)*(1-Math.exp(-dt*(reaching?6:3)));camZ+=((reaching?0:(s.zoom||0))-camZ)*(1-Math.exp(-dt*5));
 // hand over a little before the end, while both clips are back at the standing pose
 const left=(cur.duration||9)-cur.currentTime;const calm=cur.filler&&/^(idle|listen)/.test(cur.k)&&performance.now()-mixAt>300;let nx;if(q.length&&(calm||left<.24)){const n=load(q[0]);if(ready(n)){q.shift();go(n.k);cur.filler=false}else if(left<.24){if(go('idle'))cur.filler=true}}else if(calm&&/^talk/.test(nx=filler())&&ready(load(nx))){go(nx);cur.filler=true}else if(left<.24){let k=filler();if(!ready(load(k)))k='idle';if(go(k))cur.filler=true}
 if(ready(cur)&&!cur.seeking)put(0,cur);else if(now-goAt<600)mixAt=now;const mx=cl((performance.now()-mixAt)/240);if(prev&&!prev.still&&mx<1&&ready(prev))put(1,prev);
 const T=who.clips[cur.k],i=Math.min(T.t.length-1,Math.max(0,Math.round(cur.currentTime*16))),t=T.t[i];
 // framing: as tall as fits while keeping room for the arms; nearer brings the face up
 const z=1+camZ*(stage?1:1.5),R0=place(W,H),hh=R0.h/H*z,ww=R0.w/W*z,e=cl((z-1)*1.4);fxs+=(t[8]-fxs)*.04;fys+=(t[9]-fys)*.04;
 let fx=mixn((R0.x+R0.w/2)/W-ww*.5,(stage?.58:.5)-ww*fxs,e),fy=stage?mixn(R0.y/H,stage.top/H-R0.head*hh,Math.min(1,camZ*4)):mixn(1-hh,Math.max(1-hh,.40-fys*hh),e);
 if(tap&&tap.to){const p=at(tap.h[0],tap.h[1],R0),lim=(v,m)=>cl(v,-m,m);fx+=lim(tap.to[0]-p[0],60)*cam/W;fy+=lim(tap.to[1]-p[1],60)*cam/H}
 FR={x:fx*W,y:fy*H,w:ww*W,h:hh*H};
 f('fr',ww,hh,fx,fy);f('mixv',prev&&mx<1?mx*mx*(3-2*mx):1);f('hasR',room);f('rasp',W/H,rasp[0]/rasp[1]);f('foot',s.foot||0);f('warm',s.warm||0);f('li',s.li||0);f('bld',...bld);f('tint',1,1,1);
 for(const[n,k]of[['cH','hair'],['cS','skin'],['cC','cloth']])f(n,...hex(col[k]));f('aH',...avg[0]);f('aS',...avg[1]);f('aC',...avg[2]);
 const rx=640/480,mxx=(t[0]+t[2])/2,myy=(t[1]+t[3])/2,dx=t[2]-t[0],dy=(t[3]-t[1])*rx,hw=Math.hypot(dx,dy)/2,chin=Math.hypot(t[6]-t[4],(t[7]-t[5])*rx)/hw;
 f('ma',t[4],t[5],hw,rx);f('mb',dx/2/hw,dy/2/hw,chin,s.talk>.02&&hw>.004?1:0);f('jaw',cl(s.open*1.15,0,1.1));f('rnd',cl(s.pucker,0,1.2));f('wid',cl(s.spread));f('upl',cl(s.up,0,1.2));f('lol',cl(s.dn,0,1));f('prs',cl(s.press));f('tip',cl(s.tip));f('ap',cl(s.open));
 // the hand, once more by itself, on a small sheet lying over the button, so the finger is seen on top of it
 const ov=stage&&stage.over;if(ov){const b=tap&&tap.on&&tap.box&&cur.k==tap.k&&tap.h[0]>.03?tap.box:null;if(b){const x=Math.max(0,Math.round(b[0]*d)),y=Math.max(0,Math.round(b[1]*d)),bw=Math.min(w-x,Math.round(b[2]*d)),bh=Math.min(h-y,Math.round(b[3]*d));if(ov.width!=bw||ov.height!=bh){ov.width=bw;ov.height=bh}ov.style.cssText=`left:${x/d}px;top:${y/d}px;width:${bw/d}px;height:${bh/d}px;display:block`;
  f('cut',1);gl.enable(gl.SCISSOR_TEST);gl.scissor(x,h-y-bh,bw,bh);gl.drawArrays(gl.TRIANGLES,0,3);gl.disable(gl.SCISSOR_TEST);const o=ov.getContext('2d');o.clearRect(0,0,bw,bh);o.drawImage(cv,x,y,bw,bh,0,0,bw,bh)}else if(ov.style.display!='none')ov.style.display='none'}
 f('cut',0);gl.drawArrays(gl.TRIANGLES,0,3)}
const mixn=(a,b,t)=>a+(b-a)*t;
return{set,draw,set stage(o){stage=o},at:(x,y)=>who?at(x,y,place(cv.clientWidth,cv.clientHeight)):null,seen:(x,y)=>FR&&at(x,y,FR),hand,
 // reach for a spot: k the clip, to the page point the fingertip should land on, box the button's surroundings, cb at the moment of the tap. Seconds until then, or 0 if they can't.
 tap(k,to,box,cb){if(!who||!who.clips[k])return 0;endTap();const h=hand(k),rate=1.3;load(k);tap={k,to,box,cb,h,rate,t0:performance.now()};q=[];return(h[2]-h[3])/rate},get tapping(){return !!tap&&!tap.done},get time(){return cur?cur.currentTime:0},get open(){return Object.values(vids).map(v=>[v.k,v.direct?'direct':v.blob?'blob':'-',v.readyState])},has:k=>!!(who&&who.clips[k]),play(k){if(!who||!who.clips[k])return 0;load(k);if(q.length<8)q.push(k);return who.clips[k].t.length/16},stop(){q=[]},get who(){return who},get now(){return cur&&cur.k},get waiting(){return q.length},set filler(f){filler=f},col(c){col=c||{}},build(w,h){bld=[w,h]},async room(src){if(!src){room=0;return}const i=await img(src);rasp=[i.naturalWidth||i.width,i.naturalHeight||i.height];put(3,i,true);room=1},warm(list){list.forEach(load)},pause(){endTap();tap=null;if(stage&&stage.over)stage.over.style.display='none';for(const k in vids)vids[k].pause();const me=nth;setTimeout(()=>{if(me==nth){cur=prev=null;for(const k in vids)drop(k)}},1000)},resume(){if(cur)cur.play().catch(()=>{})}}};
