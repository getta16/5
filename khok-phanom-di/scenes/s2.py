"""2a: a straight line appears under the trowel. 2b: down through the layers to red earth. 2c: the red earth gives way to the body."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *
from kit import _shoot,FR,real_len
RW,RL=.52,1.5
def trowel(m1,m2):
    bl=mesh('blade',[(0,0,0),(.055,.105,.006),(.030,.150,.012),(0,.160,.016),(-.030,.150,.012),(-.055,.105,.006),(0,.08,.010)],[(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)]); o=link('blade',bl,m1,False)
    s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.003
    meta('neck',limb((0,.150,.016),(0,.205,.055),.0055,.0055)+limb((0,.205,.055),(0,.235,.058),.0055,.0055),m1,.003,rough=0)
    meta('handle',limb((0,.235,.058),(0,.365,.066),.0135,.0165),m2,.004,rough=0)
# ---- 2a
def floor_a(kind):
    """kind 0: dusty unscraped surface, 1: scraped surface with grave cut visible"""
    def z(x,y): return (.012*N(x,y,0,s=3)+.010*N(x,y,2,s=16) if kind==0 else .004*N(x,y,0,s=5)+.0025*N(x,y,4,s=30))+(.012 if kind==0 else 0)
    if kind==0: m=mat('dusty',(.14,.095,.06),(.27,.19,.125),5,.97,1.,60)
    else:
        m=mat('scr',(.52,.48,.42),(.72,.68,.61),7,.92,.35,45); n=m.node_tree.nodes; l=m.node_tree.links; b=next(x for x in n if x.type=='BSDF_PRINCIPLED')
        ash=b.inputs['Base Color'].links[0].from_socket; tc=next(x for x in n if x.type=='TEX_COORD')
        nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=9; nz.inputs['Distortion'].default_value=1.6
        r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.36; e[0].color=(.055,.032,.02,1); e[1].position=.62; e[1].color=(.36,.27,.19,1); x=e.new(.48); x.color=(.16,.085,.05,1)
        l.new(tc.outputs['Object'],nz.inputs['Vector']); l.new(nz.outputs[0],r.inputs[0])
        sp=n.new('ShaderNodeSeparateXYZ'); w=n.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=14
        l.new(tc.outputs['Object'],w.inputs['Vector']); l.new(tc.outputs['Object'],sp.inputs[0])
        def edge(axis,half):
            a=n.new('ShaderNodeMath'); a.operation='ABSOLUTE'; l.new(sp.outputs[axis],a.inputs[0]); k=n.new('ShaderNodeMath'); k.operation='MULTIPLY_ADD'; l.new(w.outputs[0],k.inputs[0]); k.inputs[1].default_value=.022; l.new(a.outputs[0],k.inputs[2])
            q=n.new('ShaderNodeMapRange'); q.inputs[1].default_value=half+.011+.004; q.inputs[2].default_value=half+.011-.004; l.new(k.outputs[0],q.inputs[0]); return q.outputs[0]
        mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; l.new(edge('X',RW),mu.inputs[0]); l.new(edge('Y',RL),mu.inputs[1])
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(mu.outputs[0],mx.inputs[0]); l.new(ash,mx.inputs[6]); l.new(r.outputs[0],mx.inputs[7]); l.new(mx.outputs[2],b.inputs['Base Color'])
    surf('fl',420,640,lambda u,v:((u*2-1)*2.2,(v*2-1)*3.3,z((u*2-1)*2.2,(v*2-1)*3.3)),m)
    for _ in range(700 if kind==0 else 160):
        x,y=random.uniform(-1.5,1.5),random.uniform(-2.4,2.4); r=random.uniform(.004,.016 if kind==0 else .009); ball((x,y,z(x,y)+r*.2),r,M('clay') if random.random()<.8 else M('shell'),(1,random.uniform(.6,1),.6),True)
def cam_a(t):
    e=ease(t); a=(V((RW+.34,-1.15,.62)),V((RW-.04,-.42,0))); b=(V((.30,-2.3,3.9)),V((.02,-.02,0))); k=ease((t-.42)/.58); return a[0].lerp(a[0]+V((-.02,.55,.03)),ease(t/.55)).lerp(b[0],k),a[1].lerp(a[1]+V((0,.62,0)),ease(t/.55)).lerp(b[1],k),46
def light_a():
    light('SUN',(-3,1.2,1.5),(0,0,0),3.1,(1,.86,.66),.02); light('AREA',(2,-2,3),(0,0,0),30,(.55,.7,1),2.5); world([(0,(.25,.33,.45))],.35)
# ---- 2b cutaway
SZ=1.02
STR2=[(0,(.10,.055,.035)),(.10,(.30,.21,.14)),(.17,(.12,.075,.05)),(.27,(.46,.41,.34)),(.31,(.18,.12,.08)),(.42,(.33,.23,.15)),(.50,(.13,.085,.06)),(.56,(.52,.47,.40)),(.60,(.22,.15,.10)),(.74,(.36,.26,.17)),(.80,(.17,.11,.075)),(.90,(.27,.19,.12)),(1,(.20,.14,.09))]
def cutaway():
    wm=strata_mat(-.75,1.25,.10,STR2,'cut'); fill=mat('fill',(.10,.055,.035),(.36,.27,.19),9,.95,.9,45); red=mat('redfill',(.13,.022,.012),(.33,.055,.030),8,.96,1.,70)
    def face(x0,x1,z0,z1,y,m,nu,nv,amp=1):  return surf('f',nu,nv,lambda u,v:((lambda x,z:(x,y+amp*(.018*N(x,z,1,s=4)+.007*N(x,z,5,s=19)),z))(x0+(x1-x0)*u,z0+(z1-z0)*v)),m)
    face(-3.4,-RL,-1.6,SZ,0,wm,260,320); face(RL,3.4,-1.6,SZ,0,wm,260,320); face(-RL,RL,-1.6,0,0,wm,320,190)
    face(-RL,RL,0,SZ,.98,wm,320,120); surf('sideL',60,110,lambda u,v:(-RL+.02*N(u,v,2,s=5),u*.98,v*SZ),wm); surf('sideR',60,110,lambda u,v:(RL+.02*N(u,v,8,s=5),u*.98,v*SZ),wm)
    surf('gfl',300,110,lambda u,v:((u*2-1)*RL,v*.98,.05+.03*N(u*3,v,4,s=4)+.010*N(u*3,v,4,s=20)),red)
    surf('redm',220,90,lambda u,v:((lambda x,y:(x,y,.02+.19*max(0,1-(x/1.12)**4)**.6*max(0,1-((y-.42)/.36)**4)**.7+.02*N(x,y,9,s=6)+.008*N(x,y,9,s=22)))((u*2-1)*1.2,v*.86)),red)
    surf('ground',260,120,lambda u,v:((lambda x,y:(x,y,SZ+.03*N(x,y,0,s=2)+(-.0 if abs(x)>RL or y>.98 else -3)))((u*2-1)*3.6,v*3.2)),M('top'))
    # unfired clay cylinders stacked over the body, three big pots on top
    cm=mat('cyl',(.30,.215,.145),(.47,.36,.255),9,.93,.5,50)
    for lay,(n_,zz) in enumerate(((15,.27),(13,.345),(10,.42),(7,.495),(4,.57))):
        for i in range(n_):
            for k in range(3 if lay<3 else 2):
                x=(i-(n_-1)/2)*.118+random.gauss(0,.010); y=.16+.21*k+.05*lay+random.gauss(0,.012); h=.105+random.random()*.03
                lathe('cyl',[(0,-h),(.028,-h),(.036,-h*.9),(.037,0),(.036,h*.9),(.028,h),(0,h)],18,cm,(x,y,zz+random.gauss(0,.006)),(1.57+random.gauss(0,.10),0,random.gauss(0,.16)),1,.05)
    for x,y,s_,r in((-.27,.30,1.15,(.08,.10,0)),(.05,.26,1.3,(.04,-.06,1)),(.36,.33,1.1,(-.05,-.14,2))): lathe('bp',POT,80,M('pot') if x>.3 else M('clay'),(x,y,.60),r,s_)
    for _ in range(380):
        x=random.uniform(-RL,RL); y=random.uniform(.05,.9); ball((x,y,.075+random.random()*.01),random.uniform(.006,.022),red if random.random()<.8 else M('clay'),(1,.8,.6),True)
    for _ in range(330):   # shells and sherds in the section
        x=random.choice((-1,1))*random.uniform(RL+.03,3.2) if random.random()<.75 else random.uniform(-RL,RL); z=random.uniform(-1.4,SZ-.05) if abs(x)>RL else random.uniform(-1.4,-.06)
        ball((x,.0+.018*N(x,z,1,s=4)-.002,z),random.uniform(.008,.024),M('shell') if random.random()<.45 else M('clay'),(1.3,.35,.55),True)
def cam_b(t):
    e=ease(t*.98); return V((-.10+.10*e,-3.15+1.25*e,1.75-1.18*e)),V((0,.42,1.10-.92*e)),44+6*e
def light_b():
    light('SPOT',(-1.0,.35,3.6),(.1,.42,.1),420,(1,.84,.62),.10,.95); light('AREA',(-2.4,-3.4,2.0),(0,0,.2),62,(1,.80,.58),1.6); light('AREA',(2.6,-2.6,.6),(0,0,0),20,(.45,.62,1),1.6); world([(-1,(.05,.07,.11)),(0,(.30,.36,.46)),(1,(.10,.16,.28))],.45)
# ---- 2c
def cam_c(t):
    e=ease(t); return V((-.34+.10*e,.02+.10*e,.62-.10*e)),V((.0,HY+.02+.05*e,.07)),40
def cover():
    surf('cov',300,420,lambda u,v:((lambda x,y:(x,y,.150*math.exp(-(x/.24)**4)*min(1,max(0,(1.05-y)/.14))+.030+fz(x,y)*.8+.012*N(x,y,11,s=9)+.006*N(x,y,12,s=30)))((u*2-1)*GW*1.02,-1.4+v*2.9)),M('soil'))
SH={'2a0':(cam_a,9.4,6,14),'2a1':(cam_a,9.4,6,14),'2b':(cam_b,6.6,5,16),'2c0':(cam_c,4.8,3,14),'2c1':(cam_c,4.8,4,16)}
def build(k):
    reset(int(k[1]=='b')+7)
    if k[:2]=='2a': floor_a(int(k[2])); light_a(); setup(exposure=.0)
    elif k=='2b': cutaway(); light_b(); setup(exposure=.25)
    else:
        pit()
        if k=='2c1': adult(skeleton())
        else: cover()
        light('SPOT',(-1.15,1.75,2.5),(0,HY-.1,0),330,(1,.82,.60),.10,.62); light('AREA',(.6,-1.2,1.6),(0,.5,0),10,(1,.6,.4),1.); world([(0,(.01,.014,.025))],.6); setup()
    c,d,n,sp=SH[k]; return Shot('s'+k,c,d,n,sp)
def tpos(t):
    """trowel tip: three scraping strokes along the line, then it lifts away"""
    u=min(1,t/.40)*3; k=int(min(2,u)); f=u-k; st=-.66+k*.36; y=st+.40*ease(f/.74) if f<.74 else st+.40-.04*ease((f-.74)/.26); lift=.055*math.sin(math.pi*max(0,(f-.74)/.26)) if k<2 or f>.74 else 0
    out=ease((t-.40)/.10); return V((RW+.012+.10*out,y+.35*out,.010+lift*(1-out)+.55*out))
def front(t): return max(tpos(min(q/60*t,.40)).y for q in range(61))+ (6.0*ease((t-.40)/.34) if t>.40 else 0)
def fx2a(im,P,C,sky,t,sec,s):
    n=world_noise(P,.9); m=sstep(-.03,.03,front(t)-1.05*np.abs(P[:,:,0]-RW)**1.25-P[:,:,1]+(n-.5)*.16)[:,:,None]; o=base('s2a0',sec); im=o*(1-m)+im*m
    rim=(m*(1-m)*4)*.16; im=im*(1-rim); p=f'{OUT}/trowel/{FR}t{round(sec*FPS):04d}.png'
    if os.path.exists(p):
        q=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32)/255; al=q[:,:,3:]; h=tpos(t).z; sh=cv2.GaussianBlur(np.roll(np.roll(al[:,:,0],int(26+h*500),1),int(12+h*160),0),(0,0),9+h*90); im=im*(1-.55*sh[:,:,None]); im=im*(1-al)+q[:,:,:3]*al
    return vignette(bloom(DA(im,P,C,s,sec),.85,.3),.40)
def fx2b(im,P,C,sky,t,sec,s): return vignette(bloom(DB(im,P,C,s,sec),.8,.45),.45)
def fx2c(im,P,C,sky,t,sec,s):
    n=world_noise(P,1.25); m=sstep(0,.10,ease((t-.10)/.74)*1.35-n-.55*np.clip(np.abs(P[:,:,0])/.55,0,1)*.5)[:,:,None]; wl=np.maximum(np.maximum(sstep(.22,.30,P[:,:,2]),sstep(1.38,1.45,P[:,:,1])),sstep(GW-.05,GW-.01,np.abs(P[:,:,0])))[:,:,None]; m=np.maximum(m,wl); im=base('s2c0',sec)*(1-m)+im*m; rim=m*(1-m)*4*(1-wl); im=im*(1-.22*rim)+rim*np.array([.02,.05,.13],np.float32); return vignette(bloom(DC(im,P,C,s,sec)))
DA=Dust(200,((-.4,-1.2,.02),(1.2,1.2,.6)),size=.0016,col=(.80,.92,1.),gain=.45,drift=(.05,.02,.03)); DB=Dust(260,((-1.2,-1.4,.05),(1.2,.9,1.6)),size=.0030,gain=.4); DC=Dust(420,((-.5,-.2,.10),(.5,1.2,.9)),size=.0014)
k=sys.argv[1]
if k=='trowel':
    reset(); m1=mat('steel',(.30,.29,.28),(.50,.49,.47),20,.32,.2,60); b=next(x for x in m1.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value=.85; trowel(m1,mat('wood',(.20,.08,.03),(.38,.18,.08),14,.5,.2,60)); g=group(list(col().objects),(0,0,0),(0,0,-.10),.88)
    light_a(); setup(12,.0); sc=bpy.context.scene; sc.render.film_transparent=True; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; os.makedirs(f'{OUT}/trowel/{FR}',exist_ok=True); n=round(real_len('s2a1',SH['2a1'][1])*FPS); t0=time.time()
    for i in range(n):
        t=i/(n-1); p=f'{OUT}/trowel/{FR}t{i:04d}.png'
        if t>.52: break
        if not os.path.exists(p): g.location=tpos(t); setcam(cam_a(t)); _shoot(p)
    print('trowel',i,round(time.time()-t0),'s'); sys.exit()
s=build(k); main(s,{'2a1':fx2a,'2b':fx2b,'2c1':fx2c}.get(k))
