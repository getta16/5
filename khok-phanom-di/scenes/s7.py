"""The potter and a small child, seen from behind against the evening light."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nature import *
reset(71); lm=leafmat('leaf',(.016,.040,.010),(.050,.095,.022)); wm=mat('wood',(.075,.050,.034),(.17,.12,.082),8,.9,.7,40)
def ter(x,y): return .34-.10*max(0,y-1.1)+.030*N(x,y,0,s=.8)+.010*N(x,y,2,s=4)
surf('ter',420,420,lambda u,v:((u*2-1)*9,-5+v*13,ter((u*2-1)*9,-5+v*13)),mat('mud',(.10,.062,.036),(.26,.185,.115),2.5,.94,.8,26,dist=.03)); water(sc=1.3,bump=.30,deep=(.02,.03,.04)); far_trees(120,6.5,lm)
a=figure('sit',seed=5); zz=ter(0,0)-.02; group(a,(-.16,0,zz),(0,0,-.06)); b=figure('sit',child=True,seed=9); group(b,(.50,.16,ter(.5,.16)-.012),(0,0,.16),.56)
lathe('pot',POT,90,mat('wet',(.115,.060,.035),(.21,.115,.066),7,.30,.25,60),(-.16,.42,ter(-.16,.42)+.04),(0,0,0),1.25); lathe('potc',POT,64,M('clay'),(.47,.37,ter(.47,.37)+.02),(0,0,0),.52)
lathe('av',ANVIL,64,M('clay'),(-.66,-.02,ter(-.66,-.02)+.048),(-.2,1.25,2.6),1.15); lathe('avc',ANVIL,64,M('clay'),(.86,.10,ter(.86,.10)+.022),(-.1,1.22,.4),.5)
for x,y,s_,m in((-.98,.42,1.7,'pot'),(-.70,.66,1.35,'clay'),(-1.28,.78,2.0,'clay'),(1.10,.62,1.6,'pot'),(1.42,.30,1.3,'clay'),(-.86,-.36,1.0,'pot')): lathe('p',POT,80,M(m),(x,y,ter(x,y)-.004),(random.gauss(0,.03),random.gauss(0,.03),0),s_,.01)
for i,(x,y,h) in enumerate(((-4.4,9,5.2),(-7.6,12,6.4),(5.0,10.5,5.4),(8.4,14,7),(-12,18,7.4),(13,20,7.6))): mangrove((x,y,-.25),h,i+40,6000,lm,wm)
for _ in range(260): x,y=random.uniform(-2.4,2.4),random.uniform(-2.0,1.6); r=random.uniform(.004,.018); ball((x,y,ter(x,y)+r*.2),r,M('shell') if random.random()<.4 else M('clay'),(1.2,.8,.5),True)
SUN=V((.55,30,3.6))
light('SUN',SUN,(0,0,.4),6.0,(1,.56,.26),.02); light('AREA',(-1.8,-3.2,2.6),(0,0,.5),20,(1,.74,.55),2.4); light('AREA',(2.5,-1.5,2.2),(.3,0,.4),14,(.6,.7,1),2.)
world([(-1,(.10,.08,.08)),(0,(1.25,.60,.24)),(.07,(1.05,.52,.27)),(.20,(.62,.38,.34)),(.5,(.20,.22,.36)),(1,(.07,.11,.24))],.9); setup(exposure=.05)
def cam(t): e=ease(t); return V((.06+.10*e,-2.05-.55*e,1.02+.14*e)),V((.13,.35,.70+.03*e)),42
s=Shot('s7',cam,11.4,5,16)
DU=Dust(170,((-1.6,-.9,.3),(1.6,3.,2.)),size=.0035,col=(.35,.65,1.),gain=.8,seed=12)
def fx(im,P,C,sky,t,sec,s):
    z=np.linalg.norm(P-C[1].astype(np.float32),axis=-1); h=(np.clip((np.minimum(z,260)-7)/210,0,.66)*np.where(sky,.20,1)).astype(np.float32)[:,:,None]; im=im*(1-h)+np.array([.42,.66,.98],np.float32)*h
    x,y,zz=s.project([C[1]+(SUN-V((0,0,.4)))*20],C); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); d=np.sqrt((xx-x[0])**2+(yy-y[0])**2); g=np.exp(-(d/46)**2)*1.4*sky+np.exp(-d/260)*.50*np.where(sky,1,.45); im=im+g[:,:,None].astype(np.float32)*np.array([.42,.72,1.],np.float32)
    return vignette(bloom(DU(im,P,C,s,sec),.78,.5,30),.40)
main(s,fx,ripple)
