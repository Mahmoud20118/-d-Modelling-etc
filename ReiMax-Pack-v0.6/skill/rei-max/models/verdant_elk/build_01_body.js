// Verdant Elk 01/05: TORSO, NECK CORE, LEGS, CUFFS, HOOVES, BELLY. Run FIRST (it resets the scene), then 02..05 each in its own forma_code call.
// Sources (Blender era, %USERPROFILE%\Documents\Creatures\Verdant Elk\spirit_build\): elk_tables.py (leg and trunk rows measured from the
//   stage-1 traces; the MOST TRUSTWORTHY numbers), elk_body.py (chest prow, waist pinch, hoof split), lines_job.json (traced part polygons).
//   Re-read against sheet.webp by eye: trunk rings re-shaped (belly tuck, round rump, deeper chest prow), neck rebuilt as a sloped stack
//   (old table had a 27 px deep neck at row 320), thin leg rows widened to 30 px minimum depth.
// Frame: x = dx*0.02, y = (s-580)*0.02, z = (615-r)*0.02. Z up, creature faces -Y. dx = offset from the centre line, s = side-view column,
//   r = row of the 2000x667 sheet. Near legs are +x, far legs -x (check: the Forma side view shows the near set).
// RESULT (2026-12-03): 25 parts, 0 errors, 1,084 tris. Reads as a loaf on four legs until the coverings (04, 05) go on.
// KNOWN GAPS: ring torso has no shoulder or haunch masses of its own (the plates in 04 carry them); belly band is nearly black.
await forma.reset();
const f=(n)=>Number(n).toFixed(4); const hex=(h)=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
const COL={bark:'6e3b1b',bark_light:'a35d2b',bark_dark:'482511',bark_deep:'2c170b',tan:'d29159',tan_light:'eeb47d',tan_dark:'9c5f34',belly:'3a2820',hoof:'3c2f2b',nose:'29201f',face:'74452c',face_light:'9a6341',muzzle:'d8b48a',ear_in:'e6c49a',glow:'93f20c',lime:'b9e30c',lime_shade:'93c40c',leaf:'54a420',leaf_shade:'3b861f',deep:'27692a',deep_shade:'184f23',antler:'6c3518',void:'150f10'};
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=(a)=>Math.hypot(...a),nrm=(a)=>{const l=len(a)||1;return [a[0]/l,a[1]/l,a[2]/l];},add3=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const P3=(p)=>`(${f(p[0])},${f(p[1])},${f(p[2])})`; const H=(pts)=>`hull([${pts.map(P3).join(',')}])`;
const GROUND=615,MIDDLE=580,UNIT=.02; const W=(dx,s,r)=>[dx*UNIT,(s-MIDDLE)*UNIT,(GROUND-r)*UNIT]; const mirrorX=(p)=>[-p[0],p[1],p[2]];
const parts=[]; const add=(name,expr,colour)=>parts.push([name,`${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullB=(name,pts,colour,both=true)=>{const w=pts.map(p=>W(...p));add(name+(both?' R':''),H(w),colour);if(both)add(name+' L',H(w.map(mirrorX)),colour);};
const hullC=(name,pts,colour)=>{const full=pts.concat(pts.filter(p=>p[0]).map(p=>[-p[0],p[1],p[2]]));add(name,H(full.map(p=>W(...p))),colour);};
const skinE=(rings)=>`skin([${rings.map(rg=>'['+rg.map(P3).join(',')+']').join(',')}])`;
const skinB=(name,rings,colour,both=false)=>{const w=rings.map(rg=>rg.map(p=>W(...p)));add(name+(both?' R':''),skinE(w),colour);if(both)add(name+' L',skinE(w.map(rg=>rg.map(mirrorX))),colour);};
// ---- TORSO: (s, top row, bottom row, half width). One table, three masses share end rings ----
const TR=[[386,340,396,24],[396,325,410,48],[408,313,416,76],[442,309,428,80],[470,299,428,79],[500,284,428,79],[535,272,427,77],[590,289,418,68],[625,292,410,63],[655,296,408,62],[676,301,410,70],[698,316,398,74],[716,320,380,72],[726,330,356,56],[733,338,348,24]];
const trunkRing=([s,top,bottom,half])=>{const t=bottom-top;return [[-half*.55,s,top],[half*.55,s,top],[half,s,top+t*.3],[half,s,bottom-t*.34],[half*.5,s,bottom],[-half*.5,s,bottom],[-half,s,bottom-t*.34],[-half,s,top+t*.3]];};
skinB('body_chest',TR.slice(0,7).map(trunkRing),'bark_light'); skinB('body_waist',TR.slice(6,10).map(trunkRing),'bark_light'); skinB('body_hips',TR.slice(9).map(trunkRing),'bark_light');
// dark belly band hugging the underside (follows the trunk surface)
{const at=(s)=>{for(let i=0;i<TR.length-1;i++){const a=TR[i],b=TR[i+1];if(s>=a[0]&&s<=b[0]){const k=(s-a[0])/(b[0]-a[0]);return [0,1,2,3].map(j=>j?a[j]+(b[j]-a[j])*k:s);}}return TR[TR.length-1];};
  const pts=[];for(const s of [415,450,500,550,600,650,690]){const [,top,bot,h]=at(s);const t=bot-top;for(const sg of [1,-1]){pts.push([sg*h*1.02,s,bot-t*.34-4]);pts.push([sg*h*.52,s,bot+.6]);}}
  hullC('body_belly',pts,'belly');}
// ---- NECK: horizontal rings stacked up to the skull, root sunk in the chest ----
const NECK=[[200,410,470,30],[238,402,490,35],[276,392,516,41],[314,388,540,50],[350,392,525,60]];
skinB('body_neck',NECK.map(([r,fr,b,h])=>[[-h*.55,fr,r],[h*.55,fr,r],[h,fr+(b-fr)*.35,r],[h,b-(b-fr)*.3,r],[h*.5,b,r],[-h*.5,b,r],[-h,b-(b-fr)*.3,r],[-h,fr+(b-fr)*.35,r]]),'bark');
// ---- LEGS: rows are (row, front s, back s, inner dx, outer dx), read off the traced leg parts; zigzag from the sheet ----
const SHOULDER=.27,MIN_DEPTH=30;
const limbRing=(row,fr,b,inner,outer)=>{const mid=(inner+outer)/2,sh=(b-fr)*SHOULDER;return [[mid,fr,row],[outer,fr+sh,row],[outer,b-sh,row],[mid,b,row],[inner,b-sh,row],[inner,fr+sh,row]];};
const deep=(rows)=>rows.map(([r,fr,b,i,o])=>{if(b-fr<MIN_DEPTH){const m=(fr+b)/2;fr=m-MIN_DEPTH/2;b=m+MIN_DEPTH/2;}return [r,fr,b,i,o];});
const FRONT_LEG=deep([[400,447,467,39,70],[430,445,467,30,77],[452,449,505,28,78],[478,453,497,31,73],[500,461,481,35,71],[525,461,489,39,67],[548,456,488,41,69],[568,449,493,34,76],[584,444,487,25,76]]);
const HIND_LEG=deep([[372,626,690,40,84],[400,630,688,40,86],[430,639,700,26,78],[452,674,726,30,78],[470,699,732,29,77],[500,691,715,40,69],[530,695,716,36,65],[552,694,716,34,67],[570,688,730,31,76],[584,682,723,27,74]]);
const FAR_FRONT=deep([[400,425,455,30,77],[430,429,450,30,77],[478,424,454,31,73],[525,420,452,39,67],[568,424,450,34,76],[584,414,434,25,76]]);
const FAR_HIND=deep([[400,615,675,40,80],[445,621,670,28,73],[480,630,685,29,74],[520,636,667,41,66],[560,639,666,35,71],[584,624,665,27,74]]);
const legs={fl:[FRONT_LEG,1],hl:[HIND_LEG,1],ff:[FAR_FRONT,-1],fh:[FAR_HIND,-1]};
const NAMES={fl:'near front',hl:'near hind',ff:'far front',fh:'far hind'};
for(const [k,[rows,sg]] of Object.entries(legs)) skinB('leg_'+NAMES[k],rows.map(r=>limbRing(...r).map(([x,s,rr])=>[sg*x,s,rr])),'bark_light');
// cuffs: tan collars a little proud of the leg between two rows (knee/hock and fetlock), from the traced cuff parts
const interp=(rows,row)=>{for(let i=0;i<rows.length-1;i++){const a=rows[i],b=rows[i+1];if(row>=a[0]&&row<=b[0]){const k=(row-a[0])/(b[0]-a[0]);return a.map((v,j)=>v+(b[j]-v)*k);}}return rows[rows.length-1];};
const cuff=(name,rows,sg,r0,r1,colour)=>{const rr=[[r0,1.0],[(r0+r1)/2,1.14],[r1,1.0]].map(([row,k])=>{const [,fr,b,i,o]=interp(rows,row);const c=(fr+b)/2,d=(b-fr)/2*k+2.5,m=(i+o)/2,w=(o-i)/2*k+2;return limbRing(row,c-d,c+d,m-w,m+w).map(([x,s,r])=>[sg*x,s,r]);});skinB(name,rr,colour);};
cuff('leg_near front knee cuff',FRONT_LEG,1,446,512,'tan');cuff('leg_near front fetlock cuff',FRONT_LEG,1,548,584,'tan');
cuff('leg_near hind hock cuff',HIND_LEG,1,450,504,'tan');cuff('leg_near hind fetlock cuff',HIND_LEG,1,548,588,'tan');
cuff('leg_far front knee cuff',FAR_FRONT,-1,436,504,'tan_dark');cuff('leg_far front fetlock cuff',FAR_FRONT,-1,548,584,'tan_dark');
cuff('leg_far hind hock cuff',FAR_HIND,-1,468,515,'tan_dark');cuff('leg_far hind fetlock cuff',FAR_HIND,-1,548,584,'tan_dark');
// ---- HOOVES: split, two toes with a dark slit (front s, back s, inner dx, outer dx) ----
const HOOVES={'near front':[433,483,21,82,1],'near hind':[673,729,21,83,1],'far front':[409,432,21,82,-1],'far hind':[612,662,21,83,-1]};
for(const [n,[fr,b,i,o,sg]] of Object.entries(HOOVES)){const m=(i+o)/2;for(const [t,a,c] of [['inner',i,m-1.5],['outer',m+1.5,o]])add(`hoof_${n} ${t}`,H([a,c].flatMap(x=>[[fr+6,578],[b-4,578],[fr,GROUND],[b,GROUND],[fr+3,GROUND-14]].map(([s,r])=>W(sg*x,s,r)))),'hoof');}
const errs=[];const ev=async(n,e)=>{try{await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g,'_')} = ${e}`);}catch(x){errs.push(n+': '+String(x.message).slice(0,110));}};
for(const [n,e] of parts)await ev(n,e);
return {parts:parts.length,errs,tris:String(await forma.inspect('tris')).split('\n')[0]};
