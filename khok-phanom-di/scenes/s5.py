"""5a: along the body to the tools by the right ankle. 5b: finished pots by firelight."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
def cam_a(t):
    e=ease(t/.62); k=ease((t-.45)/.55); a=(V((-.10,-.28,1.25)),V((-.03,.02,.05))); b=(V((-.42,HY-2.00,.72)),V((-.250,HY-1.33,.03))); c=(V((-.33,HY-1.86,.36)),V((-.262,HY-1.375,.040)))
    return a[0].lerp(b[0],e).lerp(c[0],k),a[1].lerp(b[1],e).lerp(c[1],k),46
def incised(m):
    """fine incised curvilinear bands on a burnished pot"""
    n=m.node_tree.nodes; l=m.node_tree.links; b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); tc=next(x for x in n if x.type=='TEX_COORD'); bp=b.inputs['Normal'].links[0].from_node
    sp=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sp.inputs[0]); at=n.new('ShaderNodeMath'); at.operation='ARCTAN2'; l.new(sp.outputs['Y'],at.inputs[0]); l.new(sp.outputs['X'],at.inputs[1])
    def math_(op,a,b_=None,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b_,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q.outputs[0]
    wave=math_('MULTIPLY',math_('SINE',math_('MULTIPLY',at.outputs[0],9)),.011); zz=math_('ADD',sp.outputs['Z'],wave); ln=math_('PINGPONG',zz,.0065); mask=math_('LESS_THAN',ln,.0013)
    band=math_('MULTIPLY',math_('GREATER_THAN',sp.outputs['Z'],.052),math_('LESS_THAN',sp.outputs['Z'],.112)); mk=math_('MULTIPLY',mask,band)
    mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(mk,mx.inputs[0]); src=b.inputs['Base Color'].links[0].from_socket; l.new(src,mx.inputs[6]); mx.inputs[7].default_value=(.50,.36,.24,1); l.new(mx.outputs[2],b.inputs['Base Color']); return m
def pots():
    setfs(40); gm=mat('hut',(.055,.030,.018),(.17,.10,.06),6,.97,1.,60); g=lambda x,y:.03*N(x,y,1,s=2)+.008*N(x,y,4,s=16)
    surf('g',360,360,lambda u,v:((u*2-1)*2.6,-1.3+v*5,g((u*2-1)*2.6,-1.3+v*5)),gm)
    dk=[incised(mat(f'dk{i}',a,b_,6,r,.12,70)) for i,(a,b_,r) in enumerate((((.020,.012,.009),(.10,.045,.022),.20),((.10,.030,.014),(.26,.085,.035),.24),((.030,.020,.016),(.13,.075,.045),.22)))]
    big=[(0,0),(.05,.002),(.10,.03),(.128,.075),(.122,.105),(.085,.135),(.056,.165),(.052,.18),(.085,.225),(.112,.245),(.118,.249),(.108,.242),(.080,.215),(.046,.18),(.05,.16),(.11,.105),(.116,.075),(.09,.035),(0,.012)]
    foot=[(.075,0),(.080,.004),(.058,.035),(.036,.060),(.040,.075),(.095,.098),(.130,.135),(.138,.150),(.130,.148),(.092,.110),(0,.088)]
    for i,(x,y,p,s_,m) in enumerate(((-.36,.10,big,1.25,0),(.02,.30,POT,1.55,1),(.42,.06,foot,1.45,2),(-.10,-.28,POT,.95,2),(.27,-.34,big,.80,0),(-.62,.62,POT,1.7,1),(.70,.66,big,1.6,2),(.22,.86,big,1.9,0),(-.24,.95,foot,2.1,1),(1.02,.20,POT,1.3,0),(-.98,.18,big,1.4,2))): lathe('pt',p,120,dk[m],(x,y,g(x,y)-.004),(random.gauss(0,.03),random.gauss(0,.03),random.random()*6),s_,.01)
    lathe('av',ANVIL,64,M('clay'),(-.42,-.52,g(-.42,-.52)+.016),(.3,-.9,0),1.15); lathe('av',ANVIL,64,M('clay'),(-.24,-.66,g(-.24,-.66)+.014),(.0,.0,0),1.05)
    for x,y in((.05,-.62),(.10,-.655)): ball((x,y,g(x,y)+.010),.0175,M('shell'),(1.25,.85,.62))
    for _ in range(300): x,y=random.uniform(-1.2,1.2),random.uniform(-1,1.4); r=random.uniform(.003,.011); ball((x,y,g(x,y)+r*.2),r,M('clay') if random.random()<.6 else gm,(1,.8,.6),True)
def cam_b(t): e=ease(t); return V((-.46+.40*e,-1.72+.14*e,.62-.05*e)),V((-.10+.14*e,.05,.13)),52
SH={'a':(cam_a,8.6,6,16),'b':(cam_b,4.6,4,18)}
def fx_a(im,P,C,sky,t,sec,s): return vignette(bloom(DU(im,P,C,s,sec)))
def fx_b(im,P,C,sky,t,sec,s):
    f=1+.10*math.sin(sec*9.1)*math.sin(sec*5.3+1)+.06*math.sin(sec*17.7); im=bloom(im*np.array([1-.04*(f-1),1,1],np.float32)*f,.62,.6); return vignette(SP(im,P,C,s,sec))
k=sys.argv[1]; reset(5+(k=='b'))
if k=='a':
    pit(); adult(skeleton()); tools(); crumbs(420,lambda x,y:abs(x)<.2 and y>HY-.68); grave_light(.75); light('SPOT',(.30,-.10,2.1),(-.25,HY-1.38,0),170,(1,.80,.56),.05,.36); light('AREA',(-.1,-1.4,1.5),(-.25,HY-1.4,0),5,(1,.72,.5),.7); setup(); DU=Dust(420,((-.6,-1.3,.08),(.5,.9,1.4)),size=.0014)
else:
    pots(); light('POINT',(-1.25,-.75,.42),(0,0,0),34,(1,.47,.16),.10); light('AREA',(1.6,1.8,1.7),(0,.2,.1),16,(.38,.55,1),1.2); light('AREA',(.5,-1.8,1.6),(0,0,0),3.5,(1,.6,.35),1.); world([(0,(.012,.012,.02))],.7); setup(exposure=1.05); SP=Dust(130,((-1.4,-1.,.0),(1.2,1.,1.3)),size=.0017,col=(.22,.55,1.),gain=1.5,drift=(.05,.03,.30),seed=8)
c,d,n,sp=SH[k]; main(Shot('s5'+k,c,d,n,sp,extra=(.27,.34,.47,.54) if k=='a' else (.165,.5,.835)),fx_a if k=='a' else fx_b)
