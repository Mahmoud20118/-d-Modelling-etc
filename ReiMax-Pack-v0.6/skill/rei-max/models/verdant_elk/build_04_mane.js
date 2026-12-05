// Verdant Elk 04/05: MANE and CHEST FUR (side petals, front rows, flared neck blades, back-of-neck shingles, shoulder ruffs), chest bib, glyph.
// Run after 03, own call (no reset).
// Sources: lines_job.json side parts (the hand-traced mane petals: root = first point, tip = farthest point, width = twice the max distance
//   from the root-tip axis; same method as the Blender elk_mane.py PETALS table, REUSED because those traces match the sheet), plus the front
//   view boxes (neck mane front, chest fur rows, shoulder ruff, chest bib). The Blender mane had only about 17 blades ("too sparse"); this one
//   adds 4 front rows, 4 flared blades, 12 crest shingles and 3 ruffs per side. Every blade is rooted ON the neck/chest surface (surf()).
//   Old chest-bib-side petal tip hung 20 px below the belly; pulled onto the chest.
// RESULT (2026-12-03): 75 parts, 0 errors, +2,262 tris (running total 4,676). Reads as a maned elk in front and 3q.
// KNOWN GAPS: still much thinner than the sheet's mane (the sheet has a big layered shield from head to chest, about +-95 px wide at row 300;
//   mine reaches about +-75); blades are plain flat leaves (no notches, one tone each); the beard under the chin is only the first front row.
const f=(n)=>Number(n).toFixed(4); const hex=(h)=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
const COL={bark:'6e3b1b',bark_light:'a35d2b',bark_dark:'482511',bark_deep:'2c170b',tan:'d29159',tan_light:'eeb47d',glow:'93f20c'};
const FUR={L:'tan_light',T:'tan',B:'bark_light',M:'bark',D:'bark_dark',X:'bark_deep'};
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=(a)=>Math.hypot(...a),nrm=(a)=>{const l=len(a)||1;return [a[0]/l,a[1]/l,a[2]/l];},add3=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
const P3=(p)=>`(${f(p[0])},${f(p[1])},${f(p[2])})`; const H=(pts)=>`hull([${pts.map(P3).join(',')}])`;
const GROUND=615,MIDDLE=580,UNIT=.02; const W=(dx,s,r)=>[dx*UNIT,(s-MIDDLE)*UNIT,(GROUND-r)*UNIT];
const parts=[]; const add=(name,expr,colour)=>parts.push([name,`${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullC=(name,pts,colour)=>{const full=pts.concat(pts.filter(p=>p[0]).map(p=>[-p[0],p[1],p[2]]));add(name,H(full.map(p=>W(...p))),colour);};
const leafAt=(name,a,b,wide,colour,fd)=>{const ax=sub(b,a),L=len(ax),ud=nrm(ax);let face=sub(fd,mul(ud,dot(fd,ud)));face=len(face)<1e-4?nrm(sub([0,0,1],mul(ud,ud[2]))):nrm(face);const x=nrm(cross(face,ud));
  const al=Math.atan2(face[2],ud[2])*180/Math.PI,be=-Math.asin(Math.max(-1,Math.min(1,x[2])))*180/Math.PI,ga=Math.atan2(x[1],x[0])*180/Math.PI;
  add(name,`leaf(${f(L)},${f(wide)},${f(wide*.12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`,colour);};
// leaf from sheet root to sheet tip; n = face direction in (dx,s,row) axes; both = also the mirrored (-dx) copy
const leafS=(name,root,tip,wide,colour,n,both=true)=>{for(const sg of (both?[1,-1]:[1])){const a=W(sg*root[0],root[1],root[2]),b=W(sg*tip[0],tip[1],tip[2]);leafAt(name+(both?(sg>0?' R':' L'):''),a,b,wide*UNIT,colour,[sg*n[0],n[1],-n[2]]);}};
// ---- body surface lookups (same tables as 01) so every blade is rooted ON the neck or chest ----
const NECK=[[200,410,470,30],[238,402,490,35],[276,392,516,41],[314,388,540,50],[350,392,525,60]];
const TR=[[386,340,396,24],[396,325,410,48],[408,313,416,76],[442,309,428,80],[470,299,428,79],[500,284,428,79],[535,272,427,77],[590,289,418,68],[625,292,410,63],[655,296,408,62],[676,301,410,70],[698,316,398,74],[716,320,380,72],[726,330,356,56],[733,338,348,24]];
const lerpT=(rows,v,k)=>{if(v<=rows[0][k])return rows[0];if(v>=rows[rows.length-1][k])return rows[rows.length-1];for(let i=0;i<rows.length-1;i++){const a=rows[i],b=rows[i+1];if(v>=a[k]&&v<=b[k]){const t=(v-a[k])/(b[k]-a[k]);return a.map((x,j)=>x+(b[j]-x)*t);}}};
const neckDx=(s,row)=>{if(row<198||row>352)return 0;const [,fr,b,h]=lerpT(NECK,row,0),a1=fr+.35*(b-fr),a2=b-.3*(b-fr);if(s<=fr)return .55*h;if(s<a1)return h*(.55+.45*(s-fr)/(a1-fr));if(s<=a2)return h;if(s<b)return h*(1-.5*(s-a2)/(b-a2));return .5*h;};
const trunkDx=(s,row)=>{if(s<386||s>733)return 0;const [,top,bot,h]=lerpT(TR,s,0),t=bot-top;if(row<top||row>bot)return 0;if(row<top+.3*t)return h*(.55+.45*(row-top)/(.3*t));if(row>bot-.34*t)return h*(1-.5*(row-(bot-.34*t))/(.34*t));return h;};
const surf=(s,row)=>Math.max(neckDx(s,row),trunkDx(s,row))||30;
const frontS=(row,dx)=>{const [,fr,b,h]=lerpT(NECK,row,0);const a=Math.abs(dx);return a<=.55*h?fr:fr+Math.min(1,(a-.55*h)/(.45*h))*.35*(b-fr);};
// ---- SIDE PETALS: root, tip, width read off the traced side mane parts ----
const PETALS=[['cheek tuft',[404,205],[446,227],44,'B'],['petal 1',[447,195],[493,223],43,'B'],['petal 2',[441,203],[521,250],60,'M'],['petal withers',[462,265],[562,273],41,'M'],['throat petal',[421,232],[386,274],37,'L'],['neck clump 1',[430,227],[439,287],58,'B'],['neck clump 2',[487,280],[444,305],58,'M'],['front petal',[406,268],[393,327],45,'L'],['chest petal',[425,311],[393,389],56,'L']];
for(const [n,r,t,w,tone] of PETALS) leafS('mane_'+n,[surf(r[0],r[1])*.97,r[0],r[1]],[surf(t[0],t[1])+4,t[0],t[1]],w,FUR[tone],[1,-.1,.2]);
leafS('mane_bib side',[44,411,355],[52,432,430],52,FUR.D,[1,-.1,.2]);   // traced tip (442,442) is below the belly: kept on the chest
// ---- FRONT ROWS hanging from the throat and chest: (row0, row1, [dx, width, tone]) ----
const FRONT=[[222,266,[[0,24,'L'],[17,22,'B'],[-17,22,'B'],[34,20,'M'],[-34,20,'M']]],[246,292,[[0,26,'B'],[20,24,'L'],[-20,24,'L'],[40,22,'M'],[-40,22,'M']]],[272,322,[[0,26,'M'],[12,26,'B'],[-12,26,'B'],[34,26,'L'],[-34,26,'L'],[54,24,'M'],[-54,24,'M']]],[298,350,[[26,28,'B'],[-26,28,'B'],[50,28,'M'],[-50,28,'M'],[70,26,'D'],[-70,26,'D']]]];
FRONT.forEach(([r0,r1,list],k)=>list.forEach(([dx,w,tone],i)=>{const j=((i%3)-1)*5,fs=frontS(r0,dx);leafS(`mane_front ${k}${i}`,[dx*.9,fs+2,r0],[dx*1.12,fs-9,r1+j],w,FUR[tone],[dx*.012,-1,.3],false);}));
// ---- CREST SHINGLES down the back of the neck (back view): 4 rows of 3 ----
[[195,46,'B'],[225,56,'M'],[255,60,'B'],[285,56,'M']].forEach(([r0,w,tone],k)=>{const [,fr,b,h]=lerpT(NECK,r0,0);for(const dx of [0,24,-24]){leafS(`mane_crest ${k} ${dx}`,[dx*.7,b-6,r0],[dx*1.4,b+24,r0+34],w*(dx?.75:1),FUR[dx?'M':tone],[0,.4,-.9],false);}});
// flared neck blades: widen the mane silhouette (roots on the neck side, tips flare out and down)
[[238,34,'B'],[266,38,'M'],[296,42,'B'],[326,44,'L']].forEach(([r,w,t],k)=>{const h=[35,41,48,56][k];leafS(`mane_flare ${k}`,[h*.8,438+k*6,r],[h+28+k*4,424+k*4,r+48],w,FUR[t],[.7,-.7,.2]);});
// shoulder ruffs (front view: big pale and brown blades hanging at the sides of the chest, dx 49-93, rows 276-388)
leafS('mane_ruff a',[62,430,280],[92,420,372],40,FUR.B,[.8,-.5,.1]);leafS('mane_ruff b',[70,440,300],[88,430,388],34,FUR.L,[.8,-.5,.1]);leafS('mane_ruff c',[50,415,296],[70,405,350],30,FUR.M,[.8,-.5,.1]);
// ---- CHEST BIB (dark shield) and GLYPH (green three-pronged sprout) ----
hullC('chest_bib',[[38,394,320],[30,388,350],[14,384,385],[0,390,426],[0,396,300],[36,400,306],[30,402,330],[0,402,400]],'bark_dark');
hullC('chest_glyph diamond',[[0,386,305],[0,392,305],[8,389,316],[0,386,327],[0,392,327]],'glow');
hullC('chest_glyph stem',[[3,382,326],[3,382,371],[0,388,326],[0,388,371],[0,381,371]],'glow');
hullC('chest_glyph arm',[[0,383,353],[0,388,347],[19,382,339],[21,387,334],[21,385,340],[0,386,353]],'glow');
const errs=[];const ev=async(n,e)=>{try{await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g,'_')} = ${e}`);}catch(x){errs.push(n+': '+String(x.message).slice(0,110));}};
for(const [n,e] of parts)await ev(n,e);
return {parts:parts.length,errs,tris:String(await forma.inspect('tris')).split('\n')[0]};
