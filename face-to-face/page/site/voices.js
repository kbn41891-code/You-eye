// Twenty voices that run on the viewer's own device: eight recorded styles and their blends. [name, sex, styles, rough pitch in Hz, speed]
window.Kit=(()=>{
const L=[['Bella','f',[0],220,1.2],['Luna','f',[1],195,.92],['Rosie','f',[2],207,.9],['Kiki','f',[3],300,.85],['Stella','f',[0,1],207,1.05],['Nora','f',[0,2],214,1.03],['Ivy','f',[0,3],261,.97],['June','f',[1,2],200,.9],['Wren','f',[1,3],250,.86],['Faye','f',[2,3],253,.85],
['Jasper','m',[4],176,.84],['Bruno','m',[5],105,.84],['Hugo','m',[6],174,.88],['Leo','m',[7],190,1.05],['Miles','m',[4,5],141,.84],['Theo','m',[4,6],176,.86],['Finn','m',[4,7],185,.9],['Gus','m',[5,6],137,.86],['Otto','m',[5,7],145,.9],['Ned','m',[6,7],179,.92]].map(([name,sx,mix,hz,sp])=>({name,sx,mix,hz,sp}));
let W=null,state='off',n=0,ctx=null,src=null,stopT=0,onPct=()=>{},rdy;const wait={},K={};
const start=()=>rdy||(rdy=new Promise((ok,no)=>{state='loading';const die=m=>{state='bad';K.why=m;for(const i in wait)wait[i].no(m);no(Error(m))};try{W=new Worker('v/worker.js',{type:'module'})}catch(e){return die(e.message)}
 W.onerror=e=>die(e.message||'worker');W.onmessage=({data:m})=>{if(m.pct!=null)onPct(m.pct);else if(m.ready){state='on';ok()}else if(m.fail)die(m.fail);else{const p=wait[m.id];delete wait[m.id];if(p)m.err?p.no(m.err):p.ok(m)}}}));
const make=(text,v,rate)=>new Promise((ok,no)=>{const id=++n;wait[id]={ok,no};W.postMessage({id,text,mix:v.mix,speed:v.sp*rate})});
const wake=()=>{try{ctx=ctx||new(window.AudioContext||window.webkitAudioContext)();if(ctx.state!='running')ctx.resume().catch(()=>{})}catch{}};
// plays one line; begin(when the sound starts, in page seconds)
const play=(m,pitch,begin)=>new Promise(res=>{wake();if(!ctx)return res(false);const b=ctx.createBuffer(1,m.w.length,24000);b.copyToChannel(m.w,0);src=ctx.createBufferSource();src.buffer=b;src.playbackRate.value=pitch;src.connect(ctx.destination);const at=ctx.currentTime+.03;src.onended=()=>res(true);src.start(at);begin(performance.now()/1000+.03+(ctx.outputLatency||ctx.baseLatency||0))});
return Object.assign(K,{list:L,start,make,play,wake,stop(){stopT++;if(src)try{src.stop()}catch{}},get stops(){return stopT},get state(){return state},get ctx(){return ctx},set onPct(f){onPct=f}})})();
