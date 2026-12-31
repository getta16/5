"""Puts pictures, titles, typed captions and sound together. usage: build.py out.mp4 [voice.wav]   (stills: build.py --still 12.5 out.jpg)"""
import os,re,sys,subprocess,functools,numpy as np,cv2
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pythainlp.tokenize import word_tokenize
from timeline import timeline,SHOTS,HERE
W,H,FPS=1080,1920,24; OUT=os.environ.get('KPD_OUT','/tmp/claude-0/s/656857961296/scratchpad/work'); FD=os.environ.get('KPD_FONTS','/tmp/claude-0/s/656857961296/scratchpad/fonts')
FR=os.environ.get('KPD_FR',''); T=timeline(); TOTAL=round(T['total']*FPS); SPAN=[]   # (shot, start, end)
for s in T['scenes']:
    k=(s['end']-s['start'])/sum(d for _,d in SHOTS[s['scene']]); t=s['start']
    for nm,d in SHOTS[s['scene']]: SPAN.append((nm,t,t+d*k)); t+=d*k
if os.environ.get('KPD_END'): TOTAL=round([b for n_,_,b in SPAN if n_==os.environ['KPD_END']][0]*FPS)   # partial draft up to and including this shot
XF={'s2a1':.25,'s2b':.30,'s2c1':.45,'s3a':.60,'s3b':.45,'s4a':.40,'s4b':.60,'s5a':.45,'s5b':.45,'s6':.45,'s7':.80,'s1end':1.7}
SAY={'สองห้าสองแปด':'พ.ศ. 2528','หนึ่งแสนสองหมื่นเม็ด':' 120,000 เม็ด','สามพันหกร้อยปี':' 3,600 ปี','สองร้อยห้าสิบวัน':' 250 วัน'}
WHITE=(255,255,255); PEACH=(255,184,138)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
# shot, from, to (fractions of the shot), title (text or function of 0..1), subtitle, colour
TITLES=[('s1',.02,1.,lambda u:f'{int(120000*min(1,sm(0,.36,u))):,}'+('+' if u>.36 else ''),'ลูกปัดเปลือกหอย ในหลุมศพเดียว',WHITE),
 ('s2a1',.03,.62,'มีนาคม 2528','โคกพนมดี อ.พนัสนิคม จ.ชลบุรี',WHITE),('s2b',.06,.97,lambda u:f'ลึก {max(.1,min(1,u*1.35)):.1f} เมตร' if u<.74 else 'ลึกกว่า 1 เมตร','ดินเทศสีแดง ใช้ในพิธีฝังศพ',PEACH),
 ('s3a',.06,1.,'3,600 ปีก่อน','หมู่บ้านริมปากแม่น้ำบางปะกง',WHITE),('s4a',.03,1.,lambda u:'1 เม็ด / นาที' if u<.36 else f'{max(1,round(250*sm(.36,.84,u)**1.35))} วัน','คิดเล่นๆ: นาทีละเม็ด วันละ 8 ชั่วโมง',WHITE),
 ('s4b',.10,.97,'ไกลหลายร้อย กม.','แหล่งเปลือกหอย ตามความเห็นผู้ขุดค้น',WHITE),('s5a',.42,.98,'หินดุ','เครื่องมือขึ้นรูปหม้อดินเผา',PEACH),('s5b',.08,1.,'ช่างปั้นหม้อ','ข้อสันนิษฐานของผู้ขุดค้น',WHITE),
 ('s6',.05,.46,'ห่างกัน 2 เมตร','อีกหลุมหนึ่ง ใหญ่พอสำหรับผู้ใหญ่',WHITE),('s6',.70,1.,'หินดุอันจิ๋ว','ข้างข้อเท้าขวาของเด็กวัยราวขวบครึ่ง',PEACH),('s7',.52,1.,'ช่างปั้น หรือ หมอผี?','คุณคิดว่าเธอคือใคร',WHITE),('s1end',.20,1.,'ครูมายรักไอที','เรียนรู้ประวัติศาสตร์ สนุกดีมีความรู้',WHITE)]
@functools.lru_cache(None)
def font(w,s): return ImageFont.truetype(f'{FD}/Prompt-{w}.ttf',s,layout_engine=ImageFont.Layout.RAQM)
@functools.lru_cache(4000)
def strip(txt,w,size,fill,x0=None,last=None):
    """rendered text line with a soft shadow -> (premultiplied BGR, alpha); x0 fixes the left edge while typing"""
    h=int(size*2.1); f=font(w,size); im=Image.new('L',(W,h)); d=ImageDraw.Draw(im); y=h//2; x=(W-d.textlength(txt,font=f))/2 if x0 is None else x0
    d.text((x,y),txt,font=f,fill=255,anchor='lm')
    if last: # newest letter fades in
        p=d.textlength(last,font=f); a=np.array(im).astype(np.float32); a[:,int(x+p):]*=.55; im=Image.fromarray(a.astype(np.uint8))
    sh=im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(size*.13)); s=np.minimum(np.array(sh,np.float32)/255*1.25,.80); a=np.array(im,np.float32)/255; al=a+s*(1-a); return (a[:,:,None]*np.array(fill[::-1],np.float32)/255),al[:,:,None]
def put(im,st,yc,op=1.):
    c,a=st; h=a.shape[0]; y=int(yc-h/2); r=im[y:y+h]; r*=1-a*op; r+=c*op
CL=re.compile('[เแโใไ]?[^\u0e31\u0e33-\u0e3a\u0e47-\u0e4e][\u0e31\u0e33-\u0e3a\u0e47-\u0e4e]*')
@functools.lru_cache(None)
def layout(txt):
    for a,b in SAY.items(): txt=txt.replace(a,b)
    txt=txt.replace('...','…'); f=font('Medium',62); d=ImageDraw.Draw(Image.new('L',(8,8))); lines=[txt]
    if d.textlength(txt,font=f)>860:
        ws=word_tokenize(txt,keep_whitespace=True); best=min(range(1,len(ws)),key=lambda i:max(d.textlength(''.join(ws[:i]),font=f),d.textlength(''.join(ws[i:]),font=f))); lines=[''.join(ws[:best]).strip(),''.join(ws[best:]).strip()]
    return [(l,(W-d.textlength(l,font=f))/2,CL.findall(l)) for l in lines]
@functools.lru_cache(12)
def raw(nm,i): 
    im=cv2.imread(f'{OUT}/{nm}/{FR}f{i:04d}.jpg'); 
    if im is None: raise SystemExit(f'missing frame {nm} {i}')
    return im.astype(np.float32)/255
@functools.lru_cache(None)
def count(nm): return len([f for f in os.listdir(f'{OUT}/{nm}/{FR}') if re.match(r'f\d+\.jpg',f)])
def pic(nm,u):
    n=count(nm); return raw(nm,round(min(1,max(0,u))*(n-1))).copy()
def frame(i):
    t=i/FPS; k=max(j for j,s in enumerate(SPAN) if t>=s[1]-1e-6); nm,a,b=SPAN[k]; im=pic(nm,(t-a)/(b-a)); x=XF.get(nm,0)
    if k and t-a<x: q=sm(0,x,t-a); im=pic(SPAN[k-1][0],1.)*(1-q)+im*q
    for s,f0,f1,ti,su,colr in TITLES:
        if s!=nm: continue
        ta,tb=a+f0*(b-a),a+f1*(b-a)
        if ta<=t<=tb:
            op=min(sm(ta,ta+.28,t),1-sm(tb-.22,tb,t) if f1<1 or nm=='s1end' and False else 1); u=(t-a)/(b-a) if callable(ti) else 0; tx=ti(u) if callable(ti) else ti; size=150 if len(tx)<=9 else 112 if len(tx)<=15 else 92
            if nm=='s1': size=168
            g=ImageDraw.Draw(Image.new('L',(8,8)))
            while g.textlength(tx,font=font('Bold',size))>940: size-=4
            x0=(W-g.textlength('250 วัน' if 'วัน' in tx else '120,000+',font=font('Bold',size)))/2 if (nm in('s1','s4a') and ('วัน' in tx or nm=='s1')) else None
            y=im[:int(H*.30)]; y*=1-(.42*op)*np.linspace(1,0,len(y),dtype=np.float32)[:,None,None]; put(im,strip(tx,'Bold',size,colr,x0),H*.142+(1-op)*14,op); put(im,strip(su,'Medium',46,WHITE),H*.200+(1-op)*14,op)
    for s in T['scenes']:
        for j,p in enumerate(s['phrases']):
            nx=s['phrases'][j+1]['start'] if j+1<len(s['phrases']) else min(s['end'],p['end']+1.1)
            if p['start']<=t<nx:
                L=layout(p['text']); tot=sum(len(c) for _,_,c in L); n=min(tot,1+int((t-p['start'])/max(.1,(p['end']-p['start'])*.86)*tot)); y=H*.655-(len(L)-1)*42
                for l,x0,c in L:
                    m=min(len(c),n); n-=m
                    if m>0: put(im,strip(''.join(c[:m]),'Medium',62,WHITE,round(x0,1),''.join(c[:m-1]) if m<len(c) and m>1 else None),y)
                    y+=84
    put(im,strip('ภาพจำลอง','Medium',28,(222,212,198)),H*.795,.85)
    if t<.15: im*=t/.15
    e=TOTAL/FPS-t
    if e<.7: im*=max(0,e/.7)
    return (np.clip(im,0,1)*255+.5).astype(np.uint8)
def part(a):
    i0,i1,p=a; ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-threads','2',p],stdin=subprocess.PIPE)
    for i in range(i0,i1): ff.stdin.write(frame(i).tobytes())
    ff.stdin.close(); assert ff.wait()==0; return p
if __name__=='__main__':
    if sys.argv[1]=='--still': cv2.imwrite(sys.argv[3],frame(round(float(sys.argv[2])*FPS)),[cv2.IMWRITE_JPEG_QUALITY,93]); sys.exit()
    cv2.setNumThreads(1); n=4; cut=[round(TOTAL*j/n) for j in range(n+1)]
    with ProcessPoolExecutor(n) as ex: ps=list(ex.map(part,[(cut[j],cut[j+1],f'{OUT}/part{j}.mp4') for j in range(n)]))
    open(f'{OUT}/parts.txt','w').write(''.join(f"file '{p}'\n" for p in ps)); mix=f'{OUT}/mix.wav'; subprocess.check_call([sys.executable,f'{HERE}/audio.py',mix]+sys.argv[2:3]); fd=TOTAL/FPS
    subprocess.check_call(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',f'{OUT}/parts.txt','-i',mix,'-c:v','copy','-af',f'afade=t=out:st={fd-1.2:.2f}:d=1.2,loudnorm=I=-14:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','192k','-t',f'{fd:.3f}','-movflags','+faststart',sys.argv[1]]); print('built',sys.argv[1])
