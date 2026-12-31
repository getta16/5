"""From the woman's grave across two metres of ground to the second grave, then down to the miniature anvil. No remains of the child are shown."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
DX=3.04; AV=V((-.115,-.02,0))
def cam(t):
    a=(V((-DX+.05,-1.3,4.1)),V((-DX+.05,.10,.3))); b=(V((-.05,-1.5,3.3)),V((0,.05,.2))); c=(V((-.185,-.36,.255)),V((-.100,.005,.030)))
    e=ease(t/.36); k=ease((t-.42)/.56); k=k**.8; return a[0].lerp(b[0],e).lerp(c[0],k),a[1].lerp(b[1],e).lerp(c[1],k),46
def child():
    """small bead cape lying on red earth, tiny bangle, pots, and the miniature anvil"""
    q=Quads(); cx,cy=.03,.30
    h=lambda x,y:.036*max(0,1-((x-cx)/.105)**2)**.5*max(0,1-((y-cy)/.17)**4)**.5
    for r in range(58):
        y=cy+.17-.34*r/58; x=cx-.11
        while x<cx+.11:
            x+=.0062+random.random()*.001; yy=y+random.gauss(0,.0008); z=h(x,yy)
            if z<=.003 or noise.noise(V((x*13,yy*12,9)))+.4*noise.noise(V((x*45,yy*45,2)))>.30: continue
            e=.004; nn=V((h(x-e,yy)-h(x+e,yy),h(x,yy-e)-h(x,yy+e),2*e))
            for lay in range(2): q.add(V((x,yy,fz(x,yy)+z+.002+lay*.002)),nn+V((random.gauss(0,.4),random.gauss(0,.4),0))*nn.length,.0076)
    for _ in range(1500):
        a=random.random()*6.28; d=abs(random.gauss(0,.07)); x=cx+math.cos(a)*(.10+d); y=cy+math.sin(a)*(.17+d); q.add(V((x,y,fz(x,y)+.002)),V((random.gauss(0,.4),random.gauss(0,.4),1)),.0074)
    q.beads(); surf('m',50,70,lambda u,v:((lambda x,y:(x,y,fz(x,y)-.010+h(x,y)*.95))(cx+(u*2-1)*.115,cy+(v*2-1)*.18)),M('soil'))
    lathe('bg',[(.024+.0045*math.cos(t),.007*math.sin(t)) for t in[i*6.2832/12 for i in range(13)]],48,M('shell'),(.175,.17,fz(.175,.17)+.010),(.25,.1,0))
    lathe('mini',ANVIL,72,mat('cl2',(.33,.215,.135),(.52,.375,.25),14,.8,.35,110,dist=.006),(AV.x,AV.y,fz(AV.x,AV.y)+.024),(-.10,1.18,.62),.52)
    for x,y,s_,r in((-.30,.62,1.0,(.3,.4,0)),(.33,.55,.9,(-.4,.3,2)),(.30,-.42,1.05,(.2,-.4,1))): lathe('p',POT,80,M('pot'),(x,y,fz(x,y)+.01),r,s_)
reset(6)
pit(False); adult(skeleton()); tools(); crumbs(120,lambda x,y:abs(x)<.2 and y>HY-.68); group(list(col().objects),(-DX,0,0)); have=set(col().objects)
setfs(21); pit(False); crumbs(520); child()
XS=[(-DX-4.2,-DX-GW-.03),(-DX+GW+.03,-GW-.03),(GW+.03,4.2)]; tz=lambda x,y:GD+.02*N(x,y,0,s=2)+.006*N(x,y,3,s=14)
for x0,x1 in XS: surf('top',110,200,lambda u,v:(x0+(x1-x0)*u,-4.5+9*v,tz(x0+(x1-x0)*u,-4.5+9*v)),M('top'))
for ox in(0,-DX):
    for y0,y1 in((GL+.03,4.5),(-4.5,-GL-.03)): surf('top',50,90,lambda u,v:(ox+(u*2-1)*(GW+.05),y0+(y1-y0)*v,tz(ox+(u*2-1)*(GW+.05),y0+(y1-y0)*v)),M('top'))
for _ in range(500): x,y=random.uniform(-DX-1.6,1.8),random.uniform(-2.6,2.6); r=random.uniform(.006,.024); (abs(x)<GW+.05 or abs(x+DX)<GW+.05) and abs(y)<GL+.05 or ball((x,y,tz(x,y)+r*.2),r,M('clay') if random.random()<.75 else M('shell'),(1,.8,.6),True)
light('SPOT',(-DX-1.15,1.75,2.7),(-DX,HY-.35,0),330,(1,.82,.60),.10,.62); light('SPOT',(-1.15,1.45,2.7),(0,.12,0),330,(1,.82,.60),.09,.58); light('SPOT',(-.55,-.75,1.15),(AV.x,AV.y,0),13,(1,.76,.50),.03,.30)
light('AREA',(-1.5,-3,4.2),(-1.5,0,.5),60,(.45,.62,1),3.); world([(0,(.012,.016,.028))],.7); setup()
DU=Dust(500,((-.5,-.8,.05),(.5,.9,1.6)),size=.0013)
def fx(im,P,C,sky,t,sec,s): return vignette(bloom(DU(im,P,C,s,sec)))
main(Shot('s6',cam,11.2,10,16,extra=(.50,.61,.72,.83,.94,.055,.165,.28)),fx)
