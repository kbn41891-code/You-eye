// Turns words into lip, jaw, teeth and tongue movement, sound by sound.
window.Lips=(()=>{
const PH='AA AE AH AO AW AY B CH D DH EH ER EY F G HH IH IY JH K L M N NG OW OY P R S SH T TH UH UW V W Y Z ZH'.split(' '),CH='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLM',D=new Map();
{let pv='';for(const l of DICT.split('\n')){const i=l.indexOf(' '),w=pv.slice(0,+l[0])+l.slice(1,i);D.set(w,l.slice(i+1));pv=w}}
const dec=s=>{const o=[];for(const c of s)if(c=='1')o[o.length-1].st=1;else o.push({p:PH[CH.indexOf(c)]});return o};
// Letters to sounds, for names and words that aren't in the dictionary
const R=[['tion','SH AH N'],['sion','ZH AH N'],['ough','AO'],['augh','AO'],['eigh','EY'],['igh','AY'],['tch','CH'],['sch','S K'],['dge','JH'],['ch','CH'],['sh','SH'],['th','TH'],['ph','F'],['wh','W'],['ck','K'],['ng','NG'],['qu','K W'],['kn','N'],['wr','R'],['ee','IY'],['ea','IY'],['ie','IY'],['ei','EY'],['ey','IY'],['ai','EY'],['ay','EY'],['oa','OW'],['oo','UW'],['ou','AW'],['ow','OW'],['oi','OY'],['oy','OY'],['au','AO'],['aw','AO'],['ew','UW'],['ue','UW'],['ar','AA R'],['er','ER'],['ir','ER'],['ur','ER'],['or','AO R'],['a','AE'],['b','B'],['c','K'],['d','D'],['e','EH'],['f','F'],['g','G'],['h','HH'],['i','IH'],['j','JH'],['k','K'],['l','L'],['m','M'],['n','N'],['o','AA'],['p','P'],['r','R'],['s','S'],['t','T'],['u','AH'],['v','V'],['w','W'],['x','K S'],['y','IY'],['z','Z']];
const LONG={a:'EY',i:'AY',o:'OW',u:'UW',e:'IY'};
const guess=w=>{let o=[],i=0,m=/^(.*[^aeiou])?([aeiou])([^aeiouwxy])e$/.exec(w),end=w.length-(w.length>3&&/[^aeiou]e$/.test(w)?1:0),at=m?w.length-3:-1;while(i<end){if(i==at){o.push(LONG[w[i]]);i++;continue}if(w[i]==w[i+1]&&!/[aeiou]/.test(w[i])){i++;continue}const r=R.find(r=>w.startsWith(r[0],i));if(r){o.push(...r[1].split(' '));i+=r[0].length}else i++}return o.map((p,j)=>({p,st:VO.has(p)&&!o.slice(0,j).some(q=>VO.has(q))?1:0}))};
const VO=new Set('AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split(' '));
const N1='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' '),N10='  twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
const num=n=>n<20?N1[n]:n<100?N10[n/10|0]+(n%10?' '+N1[n%10]:''):n<1000?N1[n/100|0]+' hundred'+(n%100?' '+num(n%100):''):n<1e6?(n>1099&&n<2000||n>2009&&n<2100?num(n/100|0)+' '+(n%100?(n%100<10?'oh ':'')+num(n%100):'hundred'):num(n/1000|0)+' thousand'+(n%1000?' '+num(n%1000):'')):String(n).split('').map(d=>N1[+d]).join(' ');
const sounds=word=>{let w=word.toLowerCase().replace(/[’‘]/g,"'").replace(/&/g,'and').replace(/%/g,' percent').replace(/(\d),(\d{3})/g,'$1$2').replace(/\d+/g,d=>' '+num(+d)+' ');const o=[];
 for(let q of w.split(/[^a-z']+/)){q=q.replace(/^'+|'+$/g,'');if(!q)continue;let d=D.get(q);if(!d&&/'s$/.test(q)&&D.has(q.slice(0,-2)))d=D.get(q.slice(0,-2))+CH[PH.indexOf('Z')];if(!d&&/s$/.test(q)&&D.has(q.slice(0,-1)))d=D.get(q.slice(0,-1))+CH[PH.indexOf('Z')];o.push(...(d?dec(d):guess(q.replace(/'/g,''))))}return o};
// Mouth shapes: j jaw, w lips spread(+), o lips rounded and forward, u upper lip up, d lower lip down, f lower lip to teeth, m lips pressed shut, t tongue tip up, h tongue between teeth
const V={PP:{m:1},FF:{j:.13,f:.85,u:1.05,w:.1},TH:{j:.32,u:.24,d:.25,h:1,w:.1},DD:{j:.16,u:.16,d:.28,t:.8,w:.12},LL:{j:.35,u:.20,d:.25,t:1},KK:{j:.22,u:.10,d:.18},CH:{j:.10,o:.62,u:.55,d:.60},SS:{j:.05,w:.38,u:.32,d:.48},RR:{j:.13,o:.52,u:.15,d:.18},HH:{j:.26,u:.05,d:.1},WW:{j:.09,o:1.18,u:-.4},YY:{j:.12,w:.62,u:.2,d:.3},
 AA:{j:.84,u:.12,d:.10},AE:{j:.66,w:.42,u:.25,d:.18},AH:{j:.44,u:.08,d:.10},AO:{j:.62,o:.58},EH:{j:.46,w:.34,u:.18,d:.18},IH:{j:.27,w:.32,u:.16,d:.24},IY:{j:.14,w:.88,u:.26,d:.38},UW:{j:.15,o:1.12,u:-.5},UH:{j:.24,o:.60,d:.12},OW:{j:.46,o:.92,u:-.25},ER:{j:.22,o:.42,u:.10,d:.20}};
const SH={B:'PP',M:'PP',P:'PP',F:'FF',V:'FF',TH:'TH',DH:'TH',T:'DD',D:'DD',N:'DD',L:'LL',K:'KK',G:'KK',NG:'KK',CH:'CH',JH:'CH',SH:'CH',ZH:'CH',S:'SS',Z:'SS',R:'RR',HH:'HH',W:'WW',Y:'YY',AW:'AA+UW',AY:'AA+IY',EY:'EH+IY',OY:'AO+IY',OW:'OW+UW'};
const LEN={PP:.082,FF:.090,TH:.070,DD:.058,LL:.068,KK:.066,CH:.100,SS:.092,RR:.066,HH:.050,WW:.070,YY:.060};
// How firmly each shape insists on its own position when neighbours blur into it
const DOM={PP:{all:2.2,m:6,j:6,o:.35,w:.35},FF:{all:1.2,f:5,j:3,o:.4},TH:{h:3},DD:{all:.55,t:2},LL:{t:2.4,all:.7},KK:{all:.45},HH:{all:.25},SS:{all:1,j:2.6},CH:{all:1.4,o:1.8},WW:{o:3,all:1.4},UW:{o:2.4},IY:{w:1.8}};
const KEY=['j','w','o','u','d','f','m','t','h'],PAUSE=w=>/[.!?…]["')\]]*$/.test(w)?.42:/[,;:—–]["')\]]*$/.test(w)?.20:0;
const wordSegs=w=>{const o=[];for(const{p,st}of sounds(w)){const s=(SH[p]||p).split('+'),v=VO.has(p),L=v?(st?.150:p=='AH'||p=='IH'?.062:.095)*(s[1]?1.25:1):LEN[s[0]];s.forEach((k,i)=>o.push({k,d:s[1]?L*(i?.45:.55):L,a:v?(st?1:.72):1}))}
 for(let i=1;i<o.length;i++)if(o[i].k==o[i-1].k&&!V[o[i].k].w){o[i-1].d=Math.max(o[i-1].d,o[i].d)*1.15;o.splice(i--,1)}return o};
const IPA={p:'PP',b:'PP',m:'PP',f:'FF',v:'FF','θ':'TH','ð':'TH',t:'DD',d:'DD',n:'DD','ɾ':'DD','ʔ':'KK',l:'LL',k:'KK','ɡ':'KK',g:'KK','ŋ':'KK',x:'KK','ʃ':'CH','ʒ':'CH',s:'SS',z:'SS','ɹ':'RR',r:'RR',h:'HH',w:'WW',j:'YY',i:'IY','ɪ':'IH','ᵻ':'IH',e:'EH','ɛ':'EH','æ':'AE',a:'AA','ɑ':'AA','ɒ':'AA','ɐ':'AH','ʌ':'AH','ə':'AH','ɔ':'AO',o:'OW','ʊ':'UW',u:'UW','ɚ':'ER','ɜ':'ER'};
class Track{constructor(){this.s=[];this.end=0}
 // put a word at time t, stretched by k; returns when it ends
 word(w,t,k=1){const g=wordSegs(w);for(const s of g){this.s.push({...s,c:t+s.d*k/2,d:s.d*k,v:V[s.k],dm:DOM[s.k]||{}});t+=s.d*k}this.end=t;if(this.s.length>400)this.s.splice(0,200);return t}
 text(x,t,k=1){for(const w of x.split(/\s+/)){if(!w)continue;t=this.word(w,t,k)+PAUSE(w)*k}return t}
 // speech sounds with their true lengths, straight from the voice: c symbols, d lengths, u seconds per unit
 ipa(c,d,t,u){let st=0;const end=t+d.reduce((a,b)=>a+b,0)*u;for(let i=0;i<c.length;i++){const D=d[i]*u,x=c[i];if(x=='ˈ'||x=='ˌ'){st=x=='ˈ'?1:.6;t+=D;const n=c[i+1];if(n&&IPA[n]){this.s.push({k:IPA[n],c:t,d:D,a:.6,v:V[IPA[n]],dm:DOM[IPA[n]]||{}})}continue}
  if(x=='ː'){const q=this.s[this.s.length-1];if(q){q.c+=D/2;q.d+=D}t+=D;continue}const k=IPA[x];if(!k){t+=D;continue}const vo='aeiouæɐɑɒɔəɚɛɜɪʊʌᵻ'.includes(x);this.s.push({k,c:t+D/2,d:D,a:vo?(st?1:.75):1,v:V[k],dm:DOM[k]||{}});if(vo)st=0;t+=D}
  if(this.s.length>500)this.s.splice(0,this.s.length-400);this.end=end;return end}
 shift(d){for(const s of this.s)s.c+=d;this.end+=d}
 cut(t){this.s=this.s.filter(s=>s.c-s.d*.5<t)}
 stop(t){this.s=this.s.filter(s=>s.c<t)}
 clear(){this.s=[];this.end=0}
 at(t){const o={},W={};for(const k of KEY){o[k]=0;W[k]=0}let seal=0,any=0,near=1e9;for(const s of this.s){const x=Math.abs(t-s.c);if(x>s.d*.5+.22)continue;const e=Math.max(0,x-s.d*.5);near=Math.min(near,e);const g=Math.exp(-Math.pow(x/(s.d*.5+.028),2)*1.15);any=Math.max(any,g);for(const k of KEY){const d=(s.dm[k]??s.dm.all??1)*g;o[k]+=(s.v[k]||0)*s.a*d;W[k]+=d}
   if(s.k=='PP')seal=Math.max(seal,1-Math.max(0,(x-s.d*.26)/(s.d*.32)))}
  const rest=.10*Math.max(0,1-any);for(const k of KEY)o[k]=o[k]/(W[k]+rest+1e-4);if(near>.05){const f=Math.max(0,1-(near-.05)/.14);for(const k of KEY)o[k]*=f}
  if(seal>0){const q=seal*seal*(3-2*seal);o.m=Math.max(o.m,q);for(const k of['j','u','d','h','f'])o[k]*=1-q}o.on=near<.12;return o}}
return{V,Track,sounds,wordSegs,PAUSE,time:x=>new Track().text(x,0),wtime:w=>wordSegs(w).reduce((a,s)=>a+s.d,0)}})();
