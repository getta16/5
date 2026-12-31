import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
def cam(t):
    e=ease(t); a=(V((.06,-.02,.74)),V((.02,HY-.40,.10))); b=(V((.10,-1.25,2.45)),V((0,.36,.05))); return a[0].lerp(b[0],e),a[1].lerp(b[1],e),50
reset(); pit(); K=skeleton(); adult(K); tools(); crumbs(420,lambda x,y:abs(x)<.2 and y>HY-.68); grave_light(); setup()
s=Shot('s1',cam,7.6,6,16)
d=Dust(420,((-.5,-.9,.15),(.5,1.4,2.2)))
def fx(im,P,C,sky,t,sec,s):
    im=d(im,P,C,s,sec,lambda p:math.exp(-((p[0]+.35*(p[2]))**2)*6)); return vignette(bloom(im)*min(1,.15+sec*1.6))
main(s,fx)
