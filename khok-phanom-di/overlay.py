"""Big number + word caption + 'reconstruction' label. usage: overlay.py in.png out.png fontdir"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src,out,fd=sys.argv[1:4]; im=Image.open(src).convert('RGB'); W,H=im.size
f=lambda w,s:ImageFont.truetype(f'{fd}/Prompt-{w}.ttf',round(s*W/1080),layout_engine=ImageFont.Layout.RAQM)
glow=im.filter(ImageFilter.GaussianBlur(W/60)); im=Image.blend(im,Image.composite(glow,im,im.convert('L').point(lambda v:max(0,v-90))),.35)
shade=Image.new('L',(1,H)); shade.putdata([round(150*max(0,1-y/(H*.30))) for y in range(H)]); im=Image.composite(Image.new('RGB',(W,H)),im,shade.resize((W,H)))
def text(y,t,font,fill):
    global im
    sh=Image.new('L',(W,H)); ImageDraw.Draw(sh).text((W/2,y),t,font=font,fill=255,anchor='mm',stroke_width=round(W/270))
    im=Image.composite(Image.new('RGB',(W,H)),im,sh.filter(ImageFilter.GaussianBlur(W/110)).point(lambda v:min(215,int(v*1.4))))
    ImageDraw.Draw(im).text((W/2,y),t,font=font,fill=fill,anchor='mm')
text(H*.135,'120,000+',f('Bold',168),'white'); text(H*.193,'ลูกปัดเปลือกหอย ในหลุมศพเดียว',f('Medium',50),'white')
text(H*.675,'แต่คนที่อยู่ข้างใน',f('Medium',62),'white'); text(H*.80,'ภาพจำลอง',f('Medium',30),(215,205,190))
im.save(out,quality=93)
