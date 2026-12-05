"""gridded zoomed crop of the sheet: grid_crop.py name x0 y0 x1 y1 zoom [step]; lines every STEP sheet px, labelled in sheet px"""
import sys
from PIL import Image, ImageDraw
n,x0,y0,x1,y1,z=sys.argv[1],*map(int,sys.argv[2:7]); step=int(sys.argv[7]) if len(sys.argv)>7 else 20
im=Image.open('refs/sheet.png').convert('RGB').crop((x0,y0,x1,y1)); im=im.resize((im.width*z,im.height*z),Image.NEAREST)
d=ImageDraw.Draw(im)
for x in range((x0//step+1)*step,x1,step):
    X=(x-x0)*z; d.line([(X,0),(X,im.height)],fill=(255,0,0) if x%100==0 else (255,150,150),width=1); d.text((X+2,2),str(x),fill=(200,0,0))
for y in range((y0//step+1)*step,y1,step):
    Y=(y-y0)*z; d.line([(0,Y),(im.width,Y)],fill=(0,0,255) if y%100==0 else (150,150,255),width=1); d.text((2,Y+2),str(y),fill=(0,0,200))
im.save(f'trace/g_{n}.png')
