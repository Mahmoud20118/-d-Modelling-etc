// Verdant Elk 02/05: HEAD (about 24 solids, back to front). Run after 01 in its own forma_code call (no reset; it appends).
// Sources: the Blender elk_head.py (owner: "head is still bad", "both eyes 100% hidden") was NOT reused. Every point below is my own
//   reading of sheet.webp, side view (nose 348,207; eye 392-408 x 181-191; ear tip 493,141; chin 370,232) and front view (eyes dx 17-29,
//   nose half-width 14, muzzle half 18, ear tip dx 100), measured on gridded 5-6x enlargements (ESTIMATES, +-3 px). Construction copied
//   from the approved Jungle Spirit head: skull with cut eye pockets, forehead plate, slanted brow + shadow, eye, cheek block, muzzle, pads, jaw.
// Frame/units as in 01. Parts are named head_*; close-up: forma.export(path,{parts:['head_*']}).
// RESULT (2026-12-03): 24 parts, 0 errors, +362 tris (running total 1,446). Eyes read in front and side (brow shadow trimmed so it does not cover them).
// KNOWN GAPS: muzzle is a plain wedge (sheet has a stepped, more tapered muzzle); mouth line is a thin bar; no cheek fur or beard here
//   (that is in 04/05); ear is a flat plate (sheet ear has a thick dark rim and a folded inner); not compared pixel for pixel.
const f=(n)=>Number(n).toFixed(4); const hex=(h)=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
const COL={bark:'6e3b1b',bark_light:'a35d2b',bark_dark:'482511',tan:'d29159',tan_light:'eeb47d',nose:'29201f',face:'74452c',face_light:'9a6341',muzzle:'d8b48a',ear_in:'e6c49a',glow:'93f20c',void:'150f10',brow_dark:'4a2a17'};
const P3=(p)=>`(${f(p[0])},${f(p[1])},${f(p[2])})`; const H=(pts)=>`hull([${pts.map(P3).join(',')}])`;
const GROUND=615,MIDDLE=580,UNIT=.02; const W=(dx,s,r)=>[dx*UNIT,(s-MIDDLE)*UNIT,(GROUND-r)*UNIT]; const mirrorX=(p)=>[-p[0],p[1],p[2]];
const parts=[]; const add=(name,expr,colour)=>parts.push([name,`${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullB=(name,pts,colour,both=true)=>{const w=pts.map(p=>W(...p));add(name+(both?' R':''),H(w),colour);if(both)add(name+' L',H(w.map(mirrorX)),colour);};
const hullC=(name,pts,colour)=>{const full=pts.concat(pts.filter(p=>p[0]).map(p=>[-p[0],p[1],p[2]]));add(name,H(full.map(p=>W(...p))),colour);};
const SKULL=[[30,446,160],[35,446,190],[28,444,212],[31,416,158],[36,416,184],[29,414,208],[24,394,174],[24,394,206],[0,434,150],[0,404,162]];
const SOCKET=[21,38,390,412,176,195];  // dx0,dx1,s0,s1,r0,r1: eye pocket cut from the skull
hullB('head_antler burr',[[16,406,160],[26,432,158],[24,444,150],[20,418,128],[26,436,132],[14,404,142]],'bark');
hullB('head_cheek block',[[22,400,194],[36,406,196],[37,426,214],[30,432,224],[20,410,218],[16,396,212],[28,414,206]],'face');
hullC('head_forehead plate',[[0,424,150],[11,414,155],[13,402,166],[0,397,171],[0,414,148]],'face_light');
hullB('head_brow',[[18,396,171],[34,402,166],[38,412,170],[37,413,178],[24,398,181],[20,396,177],[30,408,175]],'face_light');
hullB('head_brow shadow',[[18,394,176],[36,410,172],[37,412,177],[19,395,179],[30,400,175],[30,404,179]],'brow_dark');
hullB('head_eye',[[18,393,190],[23,392,185],[29,399,181],[30,408,185],[27,409,190],[20,400,192],[23,401,186]],'glow');
hullB('head_cheek tan',[[16,382,204],[30,396,201],[32,410,207],[22,403,214],[14,381,212],[12,392,206],[12,402,210]],'tan_light');
hullC('head_muzzle block',[[12,358,201],[14,360,214],[20,396,176],[23,396,208],[17,380,186],[0,354,200],[0,356,214]],'face_light');
hullC('head_muzzle pad',[[0,356,211],[17,362,209],[16,384,211],[12,384,227],[8,365,231],[0,360,232]],'muzzle');
hullC('head_nose',[[14,350,202],[12,351,214],[8,362,199],[8,363,218],[0,346,207],[0,358,220],[0,352,199]],'nose');
hullC('head_mouth line',[[12,362,219.5],[13,396,220],[12,362,221.8],[13,396,222.3],[0,354,220.8]],'void');
hullC('head_lower jaw',[[10,361,222],[8,361,232],[12,398,223],[13,402,233],[5,376,235],[0,367,235],[0,360,223]],'face');
hullC('head_chin plate',[[9,362,231],[10,384,232],[0,359,232],[7,368,236],[0,372,237]],'muzzle');
{ // ear: dark back plate + tan inner plate, both pushed out along the ear's face normal
  const E=[[38,432,158],[46,444,181],[64,460,189],[101,493,141],[70,452,148]]; const n=[.6,-.8]; const cen=E.reduce((a,p)=>[a[0]+p[0]/5,a[1]+p[1]/5,a[2]+p[2]/5],[0,0,0]);
  const shell=(pts,a,b)=>pts.flatMap(p=>[a,b].map(k=>[p[0]+n[0]*k,p[1]+n[1]*k,p[2]]));
  hullB('head_ear',shell(E,-2.5,.5),'face'); hullB('head_ear inner',shell(E.map(p=>p.map((v,i)=>cen[i]+(v-cen[i])*.72)),1.2,2.6),'ear_in'); }
// ---- build: skull first, then cut the sockets from it ----
const errs=[];const ev=async(n,e)=>{try{await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g,'_')} = ${e}`);}catch(x){errs.push(n+': '+String(x.message).slice(0,110));}};
for(const [n,e] of parts)await ev(n,e);
{ const full=SKULL.concat(SKULL.filter(p=>p[0]).map(p=>[-p[0],p[1],p[2]])).map(p=>W(...p)); await ev('head_skull',`${H(full)} | color(${hex(COL.face).map(f).join(',')}) | flat()`);
  const [x0,x1,s0,s1,r0,r1]=SOCKET; for(const sg of [1,-1]){const box=[];for(const x of [x0,x1])for(const s of [s0,s1])for(const r of [r0,r1])box.push(W(sg*x,s,r));try{await forma.eval(`head_skull = head_skull | cut(${H(box)})`);}catch(x){errs.push('socket '+sg+': '+String(x.message).slice(0,100));}} }
return {parts:parts.length+1,errs,tris:String(await forma.inspect('tris')).split('\n')[0]};
