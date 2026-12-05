// Verdant Elk 05/05: BODY COVERING: flank plates, dorsal shingles, rump shingles, tail tuft. Run LAST (after 04), own call, no reset.
// Sources: lines_job.json side parts (mid stripe, back stripe, haunch stripe, near hind thigh, shoulder crescent, tail tuft boxes) for the
//   plates; the rest (shoulder swoosh, flank a-d, dorsal and rump shingles) I read off the sheet by eye. The Blender elk build had NO
//   covering on the torso (owner: "torso still not fixed"); the sheet's torso is covered in long tan and brown blades, so the torso here
//   is the 01 core plus these. Plates are rooted on the trunk surface (trunkDx) so they lie on the body side.
// RESULT (2026-12-03): 63 parts, 0 errors, +2,018 tris (whole model 6,692 tris, estimate after hidden-face removal 5,782; budget 7,000).
// KNOWN GAPS: plates are plain one-tone leaves; the sheet's flank pattern is a different, denser arrangement (positions are approximate,
//   +-10 px); back view covering is two rows of shingles, the sheet has a full cascade of feather plates down the back and rump;
//   far-side plates are mirror copies of the near side (the sheet's sides differ).
const f=(n)=>Number(n).toFixed(4); const hex=(h)=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
const COL={bark:'6e3b1b',bark_light:'a35d2b',bark_dark:'482511',bark_deep:'2c170b',tan:'d29159',tan_light:'eeb47d'};
const FUR={L:'tan_light',T:'tan',B:'bark_light',M:'bark',D:'bark_dark',X:'bark_deep'};
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=(a)=>Math.hypot(...a),nrm=(a)=>{const l=len(a)||1;return [a[0]/l,a[1]/l,a[2]/l];},mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const P3=(p)=>`(${f(p[0])},${f(p[1])},${f(p[2])})`;
const GROUND=615,MIDDLE=580,UNIT=.02; const W=(dx,s,r)=>[dx*UNIT,(s-MIDDLE)*UNIT,(GROUND-r)*UNIT];
const parts=[]; const add=(name,expr,colour)=>parts.push([name,`${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const leafAt=(name,a,b,wide,colour,fd)=>{const ax=sub(b,a),L=len(ax),ud=nrm(ax);let face=sub(fd,mul(ud,dot(fd,ud)));face=len(face)<1e-4?nrm(sub([0,0,1],mul(ud,ud[2]))):nrm(face);const x=nrm(cross(face,ud));
  const al=Math.atan2(face[2],ud[2])*180/Math.PI,be=-Math.asin(Math.max(-1,Math.min(1,x[2])))*180/Math.PI,ga=Math.atan2(x[1],x[0])*180/Math.PI;
  add(name,`leaf(${f(L)},${f(wide)},${f(wide*.12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`,colour);};
// leaf from sheet root to sheet tip; n = face direction in (dx,s,row) axes; both = also the mirrored (-dx) copy
const leafS=(name,root,tip,wide,colour,n,both=true)=>{for(const sg of (both?[1,-1]:[1])){const a=W(sg*root[0],root[1],root[2]),b=W(sg*tip[0],tip[1],tip[2]);leafAt(name+(both?(sg>0?' R':' L'):''),a,b,wide*UNIT,colour,[sg*n[0],n[1],-n[2]]);}};
const TR=[[386,340,396,24],[396,325,410,48],[408,313,416,76],[442,309,428,80],[470,299,428,79],[500,284,428,79],[535,272,427,77],[590,289,418,68],[625,292,410,63],[655,296,408,62],[676,301,410,70],[698,316,398,74],[716,320,380,72],[726,330,356,56],[733,338,348,24]];
const lerpT=(rows,v,k)=>{if(v<=rows[0][k])return rows[0];if(v>=rows[rows.length-1][k])return rows[rows.length-1];for(let i=0;i<rows.length-1;i++){const a=rows[i],b=rows[i+1];if(v>=a[k]&&v<=b[k]){const t=(v-a[k])/(b[k]-a[k]);return a.map((x,j)=>x+(b[j]-x)*t);}}};
const trunkDx=(s,row)=>{const [,top,bot,h]=lerpT(TR,s,0),t=bot-top;const r=Math.min(Math.max(row,top+1),bot-1);if(r<top+.3*t)return h*(.55+.45*(r-top)/(.3*t));if(r>bot-.34*t)return h*(1-.5*(r-(bot-.34*t))/(.34*t));return h;};
// ---- FLANK PLATES: long tan and brown blades lying on the body side (root, tip, width, tone) ----
const PLATES=[['shoulder swoosh',[425,365],[560,282],34,'L'],['shoulder dark',[440,322],[600,288],30,'M'],['flank a',[500,400],[590,345],36,'D'],['flank b',[450,400],[520,350],30,'M'],['flank c',[560,330],[660,300],34,'D'],['flank d',[600,360],[690,330],40,'M'],['back stripe',[505,310],[630,300],22,'T'],['mid stripe',[520,370],[615,330],16,'L'],['haunch stripe',[637,400],[676,332],30,'L'],['thigh plate',[640,430],[700,372],40,'B'],['rump plate',[690,310],[728,350],34,'M'],['shoulder crescent',[456,313],[424,373],19,'L'],['hip plate',[698,300],[716,370],20,'L']];
for(const [n,r,t,w,tone] of PLATES) leafS('plate_'+n,[trunkDx(r[0],r[1])+.5,r[0],r[1]],[trunkDx(t[0],t[1])+2.5,t[0],t[1]],w,FUR[tone],[1,0,.05]);
// ---- TAIL TUFT: tan blades hanging from the rump (side box 681-746 x 299-387, back box dx -28..26) ----
[[[0,722,316],[0,746,386],24,'L',false],[[6,720,314],[16,738,370],20,'T',true],[[6,718,310],[22,730,350],18,'B',true],[[0,716,308],[0,734,352],26,'M',false]].forEach(([r,t,w,tone,both],i)=>leafS(`tail_tuft ${i}`,r,t,w,FUR[tone],[0,1,.2],both));
// bigger tail tuft seen from the side: three broad blades facing sideways
[[[3,720,314],[8,744,388],44,'L'],[[3,718,312],[10,738,366],40,'T'],[[3,716,310],[8,730,346],36,'B']].forEach(([r,t,w,tone],i)=>leafS(`tail_side ${i}`,r,t,w,FUR[tone],[1,0,0],true));
// dorsal shingles along the spine (facing up) so there is no bare back
[[480,'M'],[535,'B'],[590,'M'],[645,'L'],[690,'B']].forEach(([s,tone],k)=>{const top=lerpT(TR,s,0)[1];for(const dx of [0,26,-26]){leafS(`dorsal_shingle ${k} ${dx}`,[dx*.8,s,top+5],[dx*1.1,s+40,top+14],dx?36:44,FUR[dx?'M':tone],[0,0,-1],false);}});
// rump shingles on the rear face (facing back), two rows
[[318,'M'],[342,'B']].forEach(([r,tone],k)=>{for(const dx of [0,26,-26,50,-50]){leafS(`rump_shingle ${k} ${dx}`,[dx*.9,722-k*4,r],[dx*1.05,740,r+46],30,FUR[Math.abs(dx)>40?'D':tone],[0,1,.2],false);}});
const errs=[];const ev=async(n,e)=>{try{await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g,'_')} = ${e}`);}catch(x){errs.push(n+': '+String(x.message).slice(0,110));}};
for(const [n,e] of parts)await ev(n,e);
return {parts:parts.length,errs,tris:String(await forma.inspect('tris')).split('\n')[0]};
