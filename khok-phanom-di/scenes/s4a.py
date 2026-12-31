"""4a: one bead a minute, then day after day until the frame is full. 2D assembly of the rendered bead sprites."""
import os,sys,math,random,numpy as np,cv2
W,H,FPS=1080,1920,24; OUT=os.environ.get('KPD_OUT','/tmp/claude-0/s/656857961296/scratchpad/work'); DUR=7.4; FR=os.environ.get('KPD_FR',''); D=f'{OUT}/s4a/{FR}'; os.makedirs(D,exist_ok=True); sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import timeline as tl
REAL=DUR
if FR: q_=next(x for x in tl.timeline()['scenes'] if x['scene']==4); REAL=DUR*(q_['end']-q_['start'])/sum(d for _,d in tl.SHOTS[4])
SP=[cv2.imread(f'{OUT}/bead{i}.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/(65535 if cv2.imread(f'{OUT}/bead{i}.png',cv2.IMREAD_UNCHANGED).dtype==np.uint16 else 255) for i in range(7)]
for s in SP: s[:,:,:3]*=s[:,:,3:]           # premultiply
U=360/1.16; PITCH=.272; random.seed(4); R=np.random.RandomState(4)
ease=lambda t:(lambda t:t*t*(3-2*t))(min(1,max(0,t)))
FIRST=7; drops=[]; t=.10
for k in range(26): drops.append(t); t+=max(.085,.46*.86**k)      # landing times of the first cord's beads
def scale(t): return 300*math.exp(-ease((t-2.5)/3.7)*math.log(300/33.))
VAR=R.randint(0,7,(61,420)); JX=R.randn(61,420)*.013; JY=R.randn(61,420)*.006
cd=R.rand(61)*.9+np.abs(np.arange(61)-30)*.018; cs=.8+R.rand(61)*.5; cd[30]=-9
def height(c,t):
    if c==30: 
        n=FIRST+sum(1 for d in drops if d<=t); return n+max(0,(t-2.7))**2.6*7.5
    return 230*max(0,(t-2.75-cd[c]))**1.9/(3.0-cd[c]*.6)**1.9*cs[c]
def paste(im,p,x,y):
    h,w=p.shape[:2]; x,y=int(round(x)),int(round(y)); x0,y0,x1,y1=max(0,x),max(0,y),min(im.shape[1],x+w),min(im.shape[0],y+h)
    if x1<=x0 or y1<=y0: return
    q=p[y0-y:y1-y,x0-x:x1-x]; r=im[y0:y1,x0:x1]; r*=1-q[:,:,3:]; r+=q
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); BG=np.exp(-(((xx-W*.42)/760)**2+((yy-H*.44)/980)**2))[:,:,None]; bok=[(R.rand()*W,R.rand()*H*.8,40+R.rand()*90,R.rand()) for _ in range(16)]
BK=np.zeros((H,W),np.float32)
for x,y,r,a in bok: cv2.circle(BK,(int(x),int(y)),int(r),.10+.16*a,-1,cv2.LINE_AA)
BK=cv2.GaussianBlur(BK,(0,0),9)[:,:,None]; V=(1-.45*np.clip(((xx/W-.5)**2*1.5+(yy/H-.5)**2*1.3)*2,0,1))[:,:,None]
for i in range(round(REAL*FPS)):
    t=i/FPS*DUR/REAL; s=scale(t); ss=2 if s<120 else 1; S=s*ss; ph=2*math.pi*(0.0+max(0,t-2.4)*1.25); day=.5+.5*math.cos(ph) if t>2.4 else 1.; day=1-(1-day)*.72*ease((t-2.4)/.4)*(1-ease((t-6.1)/.6))
    c1=np.array([.10,.20,.42],np.float32)*day+np.array([.20,.10,.05],np.float32)*(1-day); c0=np.array([.018,.035,.075],np.float32)*day+np.array([.045,.022,.012],np.float32)*(1-day); im=c0+(c1-c0)*BG; im=im+BK*c1*1.5
    L=np.zeros((H*ss,W*ss,4),np.float32); base=H*ss*(.86+.17*ease((t-2.5)/3)); k=S/U; P=[cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) for q in SP]; ph_,pw=P[0].shape[:2]; tint=np.array([.90,.97,1.,1],np.float32)*(day)+np.array([.62,.44,.34,1.],np.float32)*(1-day); P=[p*tint for p in P]
    half=int(W/2/s)+2
    for c in range(30-min(30,half),31+min(30,half)):
        x=W*ss/2+(c-30)*S*1.02; wd=max(1,int(S*.030)); cv2.line(L,(int(x),0),(int(x),H*ss),(float(.30*tint[0]),float(.42*tint[1]),float(.56*tint[2]),1.),wd,cv2.LINE_AA)
        h=height(c,t); n=int(min(418,h)); nm=int(base/(S*PITCH))+4
        for j in range(min(n,nm)): paste(L,P[VAR[c,j]],x-pw/2+JX[c,j]*S,base-j*S*PITCH-ph_/2+JY[c,j]*S)
        if c==30 and t<4:                      # beads sliding down the first cord
            for q,dt in enumerate(drops):
                if 0<dt-t<.34: j=FIRST+q; y1=base-j*S*PITCH; fall=(dt-t)/.34; paste(L,P[VAR[c,j]],x-pw/2,y1-ph_/2-(1-(1-fall)**2)*(y1+S))
        elif n<nm and h>1:                     # streaming beads above each growing cord
            f=(h*2.3)%1
            for q in range(3): j=n+2+q*3-f*3; paste(L,P[VAR[c,(n+q)%400]],x-pw/2,base-j*S*PITCH*(1+.15*q)-ph_/2)
    if ss>1: L=cv2.resize(L,(W,H),interpolation=cv2.INTER_AREA)
    sh=cv2.GaussianBlur(L[:,:,3],(0,0),max(3,s*.07)); sh=np.roll(np.roll(sh,int(s*.09),1),int(s*.05),0)[:,:,None]; im=im*(1-.6*sh); im=im*(1-L[:,:,3:])+L[:,:,:3]
    b=np.maximum(im-.78,0); im=im+cv2.GaussianBlur(b,(0,0),16)*.5; cv2.imwrite(f'{D}/f{i:04d}.jpg',(np.clip(im*V,0,1)*255+R.rand(H,W,1)*.9).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95])
print('s4a done',i+1)
