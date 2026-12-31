"""plants, huts and boats for the outdoor shots"""
from kit import *
def leafmat(nm,a,b): 
    m=mat(nm,a,b,1.3,.6,0); bs=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); bs.inputs['Transmission Weight'].default_value=0; return m
def mangrove(loc,h=5.,seed=0,leaves=5200,lm=None,wm=None):
    g=random.Random(seed); L_=V(loc); top=L_+V((g.uniform(-.4,.4),g.uniform(-.4,.4),h*.52)); 
    tube([L_+V((0,0,h*.16)),L_.lerp(top,.55)+V((.08,.05,h*.08)),top],h*.022,h*.014,wm)
    for i in range(11):
        a=i*.571+g.random()*.4; r=h*g.uniform(.10,.24); b=L_+V((0,0,h*g.uniform(.12,.27))); tube([b+V((math.cos(a)*r*t,math.sin(a)*r*t,-(b.z-L_.z+.25)*t**2.2+h*.03*math.sin(3.1*t))) for t in[j/8 for j in range(9)]],h*.0085,h*.0055,wm,2)
    cl=[]
    for i in range(13):
        a=i*2.4; r=h*.30*math.sqrt((i+.5)/13); c=top+V((math.cos(a)*r,math.sin(a)*r,h*(.24-.55*(r/h)**2*3)+g.uniform(-.05,.07)*h)); cl.append((c,h*g.uniform(.10,.155))); tube([top-V((0,0,h*.05)),top.lerp(c,.5)+V((0,0,h*.02)),c],h*.009,h*.003,wm,2)
    q=Quads()
    for _ in range(leaves):
        c,r=g.choice(cl); d=V((g.gauss(0,1),g.gauss(0,1),g.gauss(0,.8))).normalized(); p=c+V((d.x*r*1.35,d.y*r*1.35,d.z*r*.85))*g.uniform(.72,1.05); q.leaf(p,d+V((g.gauss(0,.5),g.gauss(0,.5),g.gauss(0,.4))),V((g.gauss(0,.6),g.gauss(0,.6),1)),h*g.uniform(.026,.042),h*.017)
    q.raw(lm)
def palm(loc,h=7.,seed=0,lm=None,wm=None):
    g=random.Random(seed); L_=V(loc); bx,by=g.uniform(-1,1),g.uniform(-.6,.6); P_=[L_+V((bx*t**1.7,by*t**1.7,h*t)) for t in[i/9 for i in range(10)]]; tube(P_,h*.017,h*.011,wm); T=P_[-1]; q=Quads()
    for i in range(19):
        a=i*2.4+g.random()*.3; up=g.uniform(-.1,.95); R=h*g.uniform(.33,.42); d=V((math.cos(a),math.sin(a),0)); pt=[T+d*R*t+V((0,0,R*(up*t-1.05*t*t))) for t in[j/17 for j in range(18)]]; tube(pt,h*.0035,h*.0012,wm,1,'fr')
        for j in range(1,17):
            for k in(0,.5):
                p=pt[j].lerp(pt[j+1],k); tg=(pt[j+1]-pt[j]).normalized(); sd=tg.cross(V((0,0,1))).normalized()
                for s in(1,-1): q.leaf(p,sd*s+tg*.65+V((0,0,-.45-g.random()*.35)),V((0,0,1))+sd*s*.3,R*.25*math.sin(math.pi*(j+1.5)/19)**.6,R*.036)
    q.raw(lm)
def hut(loc,rot=0,w=3.0,l=4.2,fl=1.15,seed=0,wm=None,tm=None):
    g=random.Random(seed); have=set(col().objects)
    for x in(-w/2,0,w/2):
        for y in(-l/2,0,l/2): tube([(x+g.gauss(0,.03),y,-1.2),(x+g.gauss(0,.03),y,fl+(1.55 if x else 2.7))],.062,.050,wm,2)
    for i in range(26): y=-l/2-.1+(l+.2)*i/25; tube([(-w/2-.18,y,fl+g.gauss(0,.01)),(w/2+.18,y,fl+g.gauss(0,.01))],.042,.036,wm,1)
    pm=mat('wallmat%d'%seed,(.16,.10,.055),(.30,.20,.11),9,.95,.8,50)
    for x in(-w/2,w/2): surf('wl',40,16,lambda u,v:(x+.02*N(u*6,v*3,seed,s=2),(-l/2)+l*u,fl+1.45*v),pm)
    surf('wb',30,16,lambda u,v:(-w/2+w*u,l/2+.02*N(u*6,v*3,7,s=2),fl+1.5*v),pm); surf('wf',30,16,lambda u,v:(-w/2+w*.42*u,-l/2+.02*N(u*6,v*3,9,s=2),fl+1.45*v),pm)
    q=Quads(); rh,ov=2.75,.62
    for s in(1,-1):
        for r in range(17):
            for i in range(150):
                t=(r+g.random()*.9)/17; y=-l/2-ov+(l+2*ov)*(i+g.random())/150; x=s*(w/2+ov)*(1-t); z=fl+1.15+(rh-1.15)*(1-(1-t)**1.12); q.leaf((x*.97,y,z+.10+g.random()*.035),(s,g.gauss(0,.13),-.80+g.gauss(0,.07)),(s*.6,0,1),g.uniform(.42,.70),.042)
    for i in range(200): y=-l/2-ov+(l+2*ov)*i/200; s=g.choice((1,-1)); q.leaf((0,y,fl+rh+.13),(s,g.gauss(0,.2),-.6),(0,0,1),.45,.05)
    q.raw(tm,'thatch'); surf('u',2,2,lambda u,v:((u*2-1)*(w/2+ov)*.96,(v*2-1)*(l/2+ov*.9),fl+1.08+(rh-1.08)*(1-abs(u*2-1))),pm)
    tube([(-w*.14,-l/2-.95,-.6),(-w*.05,-l/2-.15,fl)],.035,.03,wm,1); tube([(w*.10,-l/2-.95,-.6),(w*.13,-l/2-.15,fl)],.035,.03,wm,1)
    for i in range(6): t=i/5.; tube([(-w*.14+.09*w*t,-l/2-.95+.8*t,-.45+(fl+.40)*t),(w*.10+.03*w*t,-l/2-.95+.8*t,-.45+(fl+.40)*t)],.022,.022,wm,1)
    group([o for o in col().objects if o not in have],loc,(0,0,rot))
def canoe(loc,rot,wm,L_=4.4):
    f=lambda u,v:(lambda s,a:(s*L_/2,math.sin(a)*.34*(1-abs(s)**2.6)**.7,-.30*math.cos(a)*(1-abs(s)**3.5)**.6+.16+.24*abs(s)**3))(u*2-1,(v*2-1)*1.45); o=surf('canoe',70,18,f,wm); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.045; o.location=loc; o.rotation_euler=(0,0,rot); return o
def water(m_=None,deep=(.010,.045,.050),rough=.06,sc=1.,bump=.35,size=600,ease_=True):
    m=bpy.data.materials.new('water'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*deep,1); b.inputs['Roughness'].default_value=rough; b.inputs['IOR'].default_value=1.33
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1*sc,2.2*sc,1); t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=1.4; t.inputs['Detail'].default_value=5; bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.10
    l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],t.inputs['Vector']); l.new(t.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal']); o=surf('water',2,2,lambda u,v:((u*2-1)*size,(v*2-1)*size,0),m); return o

def far_trees(y=120,h=6.5,lm=None,w=420):
    """hazy tree line"""
    for k,(yy,hh) in enumerate(((y,h),(y+30,h*1.45))): surf('far',700,14,lambda u,v:((u*2-1)*w,yy+5*math.sin(v*2.6),-.3+hh*v*(.62+.38*N(u*w*.05,k*9,0,s=1)+.20*N(u*w*.3,k*9,3,s=1))),lm)
