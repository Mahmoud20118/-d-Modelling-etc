"""S1: silhouette landmarks per view, from refs/sheet.png (sheet px). Deterministic, no randomness."""
import numpy as np
from PIL import Image
im = np.asarray(Image.open('refs/sheet.png').convert('RGB')).astype(int)
VIEWS = {'front': (8,70,396,520), 'side': (412,85,772,520), 'back': (776,90,1162,520), 'head': (1170,70,1512,510)}
GROUND_ROW = 512          # dark ground line under the feet
BG = np.array([240,239,240]); TOL = 38
out = {}
for n,(l,t,r,b) in VIEWS.items():
    c = im[t:min(b,GROUND_ROW-3) if n!='head' else b, l:r]
    mask = (np.abs(c-BG).sum(2) > TOL)
    ys,xs = np.nonzero(mask)
    top,bot = ys.min()+t, ys.max()+t
    cx = (xs.min()+xs.max())/2+l
    rows = {}
    for y in range(top, bot, 20):
        row = np.nonzero(mask[y-t])[0]
        if len(row): rows[y] = (int(row.min()+l), int(row.max()+l))
    out[n] = dict(top=int(top), bottom=int(bot), left=int(xs.min()+l), right=int(xs.max()+l), centre_x=float(cx), rows=rows)
    print(n, 'top',top,'bottom',bot,'x',xs.min()+l,xs.max()+l,'centre',cx)
    for y,(a,b2) in rows.items(): print('   row',y,'x',a,b2,'w',b2-a)
open('build/landmarks_s1.py','w').write('# auto silhouette landmarks (sheet px)\nLANDMARKS = '+repr(out)+'\n')
