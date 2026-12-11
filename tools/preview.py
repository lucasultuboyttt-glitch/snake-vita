import sys
from PIL import Image
A='../assets/'
im=Image.open(A+'sky.png').convert('RGBA')
for n,x,y in [('clouds',0,20),('castle',0,0),('fog_far',0,300),('rune',30,440),('snake_00',40,196),('fog_near',0,380),('foreground',0,0),('flames',0,0),('vignette',0,0),('shade',0,0),('title',24,14),('hint',586,518)]:
    try:
        t=Image.open(A+n+'.png').convert('RGBA')
    except Exception: continue
    if n=='vignette' or n=='shade': t=t.resize((960,544))
    im.alpha_composite(t,(x,y)) if x>=0 else None
import os
for i in range(6):
    try:
        b=Image.open(A+f'btn_{i}_{"sel" if i==1 else "n"}.png').convert('RGBA'); im.alpha_composite(b,(574,186+i*54))
    except Exception: pass
im.convert('RGB').save('/home/claude/preview.png')
