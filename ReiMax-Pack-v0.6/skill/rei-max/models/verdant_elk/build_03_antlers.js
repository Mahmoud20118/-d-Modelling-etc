// Verdant Elk 03/05: ANTLERS (beam + brow tine + outer tine + mid tine, 6-sided tapered tubes) and 2 leaf clusters per side. Run after 02, own call.
// Sources: elk_antlers.py BRANCHES (beam, brow tine, outer tine paths, measured by the Blender-era session from the front and side traces)
//   REUSED as is: they match the sheet (beam rises back from the skull, bends up near s 548, tip at row 12; outer tine at s 512-528).
//   Added by me from the side/front trace boxes: a mid tine (side box 469-499 x 54-123) rooted on the beam at (470,132).
//   Leaf clusters: re-rooted from the old numbers (old cluster 2 sat at s 551 floating off the beam); now rooted on the tines at (47,432,96)
//   and (96,525,78), 5 blades each (old had 3) because the sheet shows them as wide fans in BOTH front and side view.
// RESULT (2026-12-03): 28 parts, 0 errors, +968 tris (running total 2,414). Antlers read as the sheet's in front, side, back.
// KNOWN GAPS: sheet leaf clusters are bigger and wider than mine (about 59 px across, mine about 50); tines are straight tubes (sheet tines
//   are faceted and slightly curved); the burr under the antler base is in 02; the rear tine from the side box (506-533 x 78-104) is the outer tine.
const f=(n)=>Number(n).toFixed(4); const hex=(h)=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
const COL={bark:'6e3b1b',bark_light:'a35d2b',antler:'6c3518',lime:'b9e30c',lime_shade:'93c40c',leaf:'54a420'};
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=(a)=>Math.hypot(...a),nrm=(a)=>{const l=len(a)||1;return [a[0]/l,a[1]/l,a[2]/l];},add3=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const P3=(p)=>`(${f(p[0])},${f(p[1])},${f(p[2])})`;
const GROUND=615,MIDDLE=580,UNIT=.02; const W=(dx,s,r)=>[dx*UNIT,(s-MIDDLE)*UNIT,(GROUND-r)*UNIT]; const mirrorX=(p)=>[-p[0],p[1],p[2]];
const parts=[]; const add=(name,expr,colour)=>parts.push([name,`${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const skinE=(rings)=>`skin([${rings.map(rg=>'['+rg.map(P3).join(',')+']').join(',')}])`;
const ringT=(p,t,n,r,N)=>{const b=cross(t,n);const o=[];for(let k=0;k<N;k++){const th=k*2*Math.PI/N;o.push(add3(p,add3(mul(n,r*Math.cos(th)),mul(b,r*Math.sin(th)))));}return o;};
const tubeE=(path,N=6)=>{const pts=path.map(([c,r])=>[W(...c),r*UNIT]);const rings=[];let n=null;for(let i=0;i<pts.length;i++){const t=nrm(sub(pts[Math.min(i+1,pts.length-1)][0],pts[Math.max(i-1,0)][0]));if(!n){n=nrm(cross(t,Math.abs(t[2])<.9?[0,0,1]:[1,0,0]));}else{n=nrm(sub(n,mul(t,dot(n,t))));}rings.push(ringT(pts[i][0],t,n,pts[i][1],N));}return skinE(rings);};
const mir=(path)=>path.map(([c,r])=>[[-c[0],c[1],c[2]],r]);
const tubeB=(name,path,colour,N=6)=>{add(name+' R',tubeE(path,N),colour);add(name+' L',tubeE(mir(path),N),colour);};
const leafAt=(name,a,b,wide,colour,fd)=>{const ax=sub(b,a),L=len(ax),ud=nrm(ax);let face=sub(fd,mul(ud,dot(fd,ud)));face=len(face)<1e-4?nrm(sub([0,0,1],mul(ud,ud[2]))):nrm(face);const x=nrm(cross(face,ud));
  const al=Math.atan2(face[2],ud[2])*180/Math.PI,be=-Math.asin(Math.max(-1,Math.min(1,x[2])))*180/Math.PI,ga=Math.atan2(x[1],x[0])*180/Math.PI;
  add(name,`leaf(${f(L)},${f(wide)},${f(wide*.12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`,colour);};
// leaf from sheet root to sheet tip; n = face direction in (dx,s,row) axes
const leafS=(name,root,tip,wide,colour,n,both=true)=>{for(const sg of (both?[1,-1]:[1])){const a=W(sg*root[0],root[1],root[2]),b=W(sg*tip[0],tip[1],tip[2]);leafAt(name+(both?(sg>0?' R':' L'):''),a,b,wide*UNIT,colour,[sg*n[0],n[1],-n[2]]);}};
// ---- ANTLERS ----
const BR=[['beam',[[[19,420,168],10.5],[[61,485,122],9],[[106,535,108],8.2],[[141,548,70],7.5],[[124,560,30],5.2],[[118,562,12],3.5]],'antler'],
 ['brow tine',[[[38,450,147],7.5],[[48,432,95],6],[[49,428,70],4]],'bark'],
 ['outer tine',[[[100,528,110],6.8],[[92,520,55],5.2],[[86,512,16],3.5]],'bark'],
 ['mid tine',[[[50,470,132],5],[[52,480,92],4.2],[[50,490,56],3]],'bark']];
for(const [n,path,c] of BR) tubeB('antler_'+n,path,c);
// ---- LEAF CLUSTERS (5 blades: up, two out in dx, two out in s) on the brow tine and on the outer tine ----
const CL=[[47,432,96],[96,525,78]]; const LEN=30,WIDE=22;
CL.forEach((r,k)=>{[[0,0,-LEN,'lime',[0,-1,.15]],[24,0,-LEN*.6,'lime_shade',[0,-1,.15]],[-24,0,-LEN*.6,'leaf',[0,-1,.15]],[0,22,-LEN*.6,'lime_shade',[1,0,.15]],[0,-22,-LEN*.6,'leaf',[1,0,.15]]].forEach(([dx,ds,dr,c,n],j)=>{
  leafS(`antler_leaf ${k}${j}`,r,[r[0]+dx,r[1]+ds,r[2]+dr],WIDE,c,n,true);});});
const errs=[];const ev=async(n,e)=>{try{await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g,'_')} = ${e}`);}catch(x){errs.push(n+': '+String(x.message).slice(0,110));}};
for(const [n,e] of parts)await ev(n,e);
return {parts:parts.length,errs,tris:String(await forma.inspect('tris')).split('\n')[0]};
