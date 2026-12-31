"""3a: the estuary village about 3,600 years ago. 3b: the woman in her bead garment in the sun."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nature import *
k=sys.argv[1]; reset(31 if k=='a' else 33)
lm=leafmat('leaf',(.018,.050,.012),(.070,.125,.028)); pm=leafmat('pleaf',(.030,.062,.014),(.105,.140,.036)); wm=mat('wood',(.075,.050,.034),(.17,.12,.082),8,.9,.7,40); tm=mat('thatch',(.16,.105,.052),(.40,.29,.155),2.4,.9,0)
if k=='a':
    def ter(x,y): return 2.15*math.exp(-((x-1.0)/10.5)**4-((y-29)/7.2)**2)-.62+.10*N(x,y,0,s=.35)+.03*N(x,y,2,s=1.5)
    surf('ter',300,200,lambda u,v:((u*2-1)*46,12+v*46,ter((u*2-1)*46,12+v*46)),mat('mud',(.075,.052,.034),(.21,.165,.110),1.1,.95,.8,9,dist=.05)); water()
    hut((-3.6,28.5,ter(-3.6,28.5)),.35,seed=1,wm=wm,tm=tm); hut((3.0,27.0,ter(3,27)),-.42,seed=2,wm=wm,tm=tm); hut((.2,34.0,ter(.2,34)),.05,seed=3,wm=wm,tm=tm,w=3.6,l=5)
    for i,(x,y,h) in enumerate(((-7.5,31,9.5),(-5.2,35.5,11),(6.6,32,10),(8.2,29,8.6),(3.6,37,12),(-9.5,34,8))): palm((x,y,ter(x,y)),h,i,pm,wm)
    for i,(x,y,h) in enumerate(((-11,24,6.2),(-14.5,27,7),(11.5,25,6.6),(15.5,28,7.2),(-19,31,7.4),(20,32,8),(-8.6,21.5,4.4),(9.0,21.8,4.7),(-4.6,8.3,5.4),(26,36,8),(-26,36,8))): mangrove((x,y,min(ter(x,y),.0)-.15),h,i,5200 if h>5 else 4200,lm,wm)
    canoe((1.9,17.2,.04),.45,wm); canoe((3.6,19.4,.05),.95,wm,3.8)
    far_trees(150,8,lm)
    for x,y,s_ in((-1.1,24.6,2.0),(-.5,24.4,1.6),(-1.6,24.9,1.7),(5.2,24.6,1.8)): lathe('p',POT,48,M('clay'),(x,y,ter(x,y)),(0,0,0),s_)
    for i,(x,y,r) in enumerate(((-.7,25.6,1.9),(1.7,24.4,-2.4))): group(figure('stand',beads=i==0,seed=i+3),(x,y,ter(x,y)+.02),(0,0,r))
    light('SUN',(-13,-7,6.6),(0,0,0),5.2,(1,.72,.44),.02); light('AREA',(6,-6,12),(0,28,0),1500,(.60,.72,1),12); world([(-1,(.10,.09,.09)),(0,(.98,.62,.36)),(.05,(.92,.56,.36)),(.18,(.55,.46,.46)),(.5,(.20,.29,.44)),(1,(.09,.16,.32))],1.0); setup(exposure=.30)
    def cam(t): e=ease(t); return V((-1.9+2.3*e,-3.8+4.6*e,3.1-.75*e)),V((.35,27,3.35)),40
    s=Shot('s3a',cam,6.2,5,14,tol=.02); smk=Smoke((-.2,26.4,ter(-.2,26.4)+.1),n=30,rise=.95,life=9,r0=.18,r1=1.5,a=.16,col=(.62,.68,.80)); 
    def fx(im,P,C,sky,t,sec,s):
        z=np.linalg.norm(P-C[1].astype(np.float32),axis=-1); h=(np.clip((np.minimum(z,240)-16)/300,0,.62)*np.where(sky,.12,1)).astype(np.float32)[:,:,None]; im=im*(1-h)+np.array([.50,.62,.86],np.float32)*h; return vignette(bloom(smk(im,P,C,s,sec),.70,.7,34),.38)
    main(s,fx,ripple)
else:
    def ter(x,y): return .16-.145*max(0,y-.5)+.030*N(x,y,0,s=.8)+.010*N(x,y,2,s=4)
    surf('ter',420,420,lambda u,v:((u*2-1)*9,-6+v*12,ter((u*2-1)*9,-6+v*12)),mat('mud',(.12,.080,.048),(.30,.225,.145),2.5,.93,.8,26,dist=.03)); water(sc=1.4,bump=.30)
    fo=figure('stand',seed=5); FP=V((0,.0,ter(0,0)-.012)); group(fo,FP,(0,0,-.10)); pts=[V(p)+FP for p in GL_PTS[-1] if p[1]<.02]
    for i,(x,y,h) in enumerate(((-5.4,9.5,5),(-8.6,12,6),(6.2,11,5.6),(9.6,14,6.8),(-13,17,7),(14,19,7.5),(3.2,24,7),(-4,27,7.6))): mangrove((x,y,-.25),h,i+20,6500,lm,wm)
    far_trees(110,6.5,lm)
    for _ in range(220): x,y=random.uniform(-3,3),random.uniform(-2.5,1.1); r=random.uniform(.004,.020); ball((x,y,ter(x,y)+r*.2),r,M('shell') if random.random()<.45 else M('clay'),(1.2,.8,.5),True)
    light('SUN',(-3.2,-3.8,4.6),(0,0,0),5.6,(1,.90,.74),.010); world([(-1,(.10,.10,.10)),(0,(.66,.80,.92)),(.12,(.42,.63,.88)),(.5,(.15,.34,.70)),(1,(.06,.17,.46))],.75); setup(exposure=-.25)
    def cam(t): e=ease(t); return V((-.62+.80*e,-2.75+.95*e,1.42-.05*e)),V((.0,.10,1.06+.11*e)),46
    s=Shot('s3b',cam,6.4,5,16); gl=Glints(pts,rate=2.4,size=20)
    def fx(im,P,C,sky,t,sec,s):
        z=np.linalg.norm(P-C[1].astype(np.float32),axis=-1); h=(np.clip((np.minimum(z,260)-9)/230,0,.72)*np.where(sky,.15,1)).astype(np.float32)[:,:,None]; im=im*(1-h)+np.array([.88,.80,.68],np.float32)*h; return vignette(bloom(gl(im,P,C,s,sec),.80,.5),.30)
    main(s,fx,ripple)
