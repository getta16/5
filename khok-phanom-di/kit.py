"""Shared modelling + view-interpolation renderer.

A shot is static geometry plus a camera path. A few full-quality keyframes are
path traced; every video frame then needs only a cheap position pass, and its
colour is re-projected from the nearest keyframes. Motion (dust, water, smoke,
glints) is added afterwards from the same position data.
"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import bpy, math, random, sys, time
import numpy as np, cv2
from mathutils import Vector, noise, Matrix
W,H,FPS=1080,1920,24
OUT=os.environ.get('KPD_OUT','/tmp/claude-0/s/656857961296/scratchpad/work')
V=Vector
def N(*p,s=3.): return noise.fractal(V(p)*s,1,2,5)

# ---------- scene helpers ----------
def reset(seed=15):
    random.seed(seed); np.random.seed(seed); bpy.ops.wm.read_factory_settings(use_empty=True)
    global _mats; _mats={}; _bm.clear()
def col(): return bpy.context.scene.collection
def link(name,me,mat=None,smooth=True):
    o=bpy.data.objects.new(name,me); col().objects.link(o)
    if mat: me.materials.append(mat)
    if smooth and hasattr(me,'polygons'): me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def mesh(name,v,f): m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update(); return m
def mat(name,c1,c2,scale=6,rough=.8,bump=.3,bscale=40,detail=8,dist=.018,sss=0,trans=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=rough
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.02,.008,.004)
    tc=n.new('ShaderNodeTexCoord'); t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=detail
    r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].color=(*c1,1); e[1].color=(*c2,1); e[0].position=.35; e[1].position=.65
    l.new(tc.outputs['Object'],t.inputs['Vector']); l.new(t.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        t2=n.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value=bscale; t2.inputs['Detail'].default_value=6
        bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=dist
        l.new(tc.outputs['Object'],t2.inputs['Vector']); l.new(t2.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    return m
_mats={}
PAL=dict(soil=((.085,.022,.013),(.24,.062,.032),7,.97,1.,75), bone=((.27,.10,.05),(.66,.50,.34),7,.78,.75,70),
 shell=((.80,.70,.55),(.97,.93,.84),30,.28,.05,80), pot=((.035,.022,.016),(.16,.075,.04),7,.32,.35,90),
 clay=((.30,.20,.13),(.46,.33,.22),8,.85,.4,60), top=((.20,.15,.10),(.36,.28,.19),4,.95,.7,30))
def M(k):
    if k not in _mats: _mats[k]=mat(k,*PAL[k])
    return _mats[k]
STRATA=[(0,(.22,.06,.03)),(.12,(.25,.09,.05)),(.2,(.17,.12,.08)),(.34,(.42,.37,.30)),(.40,(.15,.10,.07)),(.55,(.30,.21,.13)),(.63,(.50,.45,.38)),(.69,(.19,.13,.09)),(.85,(.28,.20,.13)),(1,(.20,.15,.10))]
def strata_mat(z0=0,z1=1,wob=.16,stops=STRATA,name='wall'):
    m=mat(name,(.2,.15,.1),(.4,.3,.2),4,.95,.9,35); n=m.node_tree.nodes; l=m.node_tree.links
    b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); tc=next(x for x in n if x.type=='TEX_COORD')
    sep=n.new('ShaderNodeSeparateXYZ'); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=7
    mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=z0; mr.inputs[2].default_value=z1
    ma=n.new('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=wob
    rr=n.new('ShaderNodeValToRGB'); e=rr.color_ramp.elements
    e[0].position,e[0].color=stops[0][0],(*stops[0][1],1); e[1].position,e[1].color=1,(*stops[-1][1],1)
    for p,c in stops[1:-1]: x=e.new(p); x.color=(*c,1)
    l.new(tc.outputs['Object'],sep.inputs[0]); l.new(tc.outputs['Object'],nz.inputs['Vector']); l.new(sep.outputs['Z'],mr.inputs[0])
    l.new(nz.outputs[0],ma.inputs[0]); l.new(mr.outputs[0],ma.inputs[2]); l.new(ma.outputs[0],rr.inputs[0]); l.new(rr.outputs[0],b.inputs['Base Color'])
    return m
def grid(nu,nv,fn):
    v=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
    f=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    return v,f
def surf(name,nu,nv,fn,m): return link(name,mesh(name,*grid(nu,nv,fn)),m)
def meta(name,els,m,res=.008,carve=None,sink=0,rough=.0022,rs=45):
    mb=bpy.data.metaballs.new(name); mb.resolution=res; mb.render_resolution=res; mb.threshold=.6
    for e in els:
        q=mb.elements.new(); q.co=e[0]; q.radius=e[1]; q.use_negative=bool(e[2]) if len(e)>2 else False
    o=bpy.data.objects.new(name,mb); col().objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    for v in me.vertices:
        c=v.co.copy()
        for q,r,dp in carve or ():
            d=(c-q).length
            if d<r: c.z-=dp*(1-(d/r)**2)**.6
        v.co=c+(v.normal*(rough*noise.fractal(c*rs,1,2,4)) if rough else V())+V((0,0,sink))
    return link(name,me,m)
def lng(a,b,r,k=1.35,n=22,bow=.0):
    a,b=V(a),V(b); els=[]; n=max(n,int((b-a).length/(r*.8)))
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); p.z+=bow*math.sin(math.pi*t); els.append((p,r*(1+(k-1)*(abs(2*t-1)**5))*1.75,False))
    sd=(b-a).normalized().cross(V((0,0,1)))*r*.8
    for e in(a,b): els+=[(e+sd,r*2.1,False),(e-sd,r*2.1,False)]
    return els
def limb(a,b,r0,r1,n=None):
    a,b=V(a),V(b); n=n or max(4,int((b-a).length/(min(r0,r1)*.45)))
    return [(a.lerp(b,i/n),(r0+(r1-r0)*i/n)*1.6) for i in range(n+1)]
def lathe(name,prof,seg,m,loc=(0,0,0),rot=(0,0,0),sc_=1,wob=0):
    v=[(r*math.cos(2*math.pi*i/seg)*(1+(wob*N(i/seg*3,z*4,0,s=1) if wob else 0)),r*math.sin(2*math.pi*i/seg),z) for r,z in prof for i in range(seg)]
    f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    o=link(name,mesh(name,v,f),m); o.location=loc; o.rotation_euler=rot; o.scale=(sc_,)*3; return o
_bm={}
def ball(loc,r,m,sc_=(1,1,1),ico=False):
    """cheap sphere: shared unit mesh per material"""
    k=(m.name,ico)
    if k not in _bm:
        nu,nv=(8,5) if ico else (22,14); v=[(math.sin(math.pi*j/nv)*math.cos(2*math.pi*i/nu),math.sin(math.pi*j/nv)*math.sin(2*math.pi*i/nu),math.cos(math.pi*j/nv)) for j in range(nv+1) for i in range(nu)]
        if ico: v=[tuple(c*(1+.22*noise.noise(V(q)*1.7)) for c in q) for q in v]
        me=mesh('ball',v,[(j*nu+i,(j+1)*nu+i,(j+1)*nu+(i+1)%nu,j*nu+(i+1)%nu) for j in range(nv) for i in range(nu)]); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); _bm[k]=me
    o=bpy.data.objects.new('ball',_bm[k]); col().objects.link(o); o.location=loc; o.scale=(r*sc_[0],r*sc_[1],r*sc_[2]); o.rotation_euler=(0,0,random.random()*6.28 if ico else 0); return o
def tube(pts,r0,r1,m,res=4,nm='tube'):
    c=bpy.data.curves.new(nm,'CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=res; sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,q in enumerate(pts): sp.points[i].co=(*q,1); sp.points[i].radius=r0+(r1-r0)*i/max(1,len(pts)-1)
    o=bpy.data.objects.new(nm,c); col().objects.link(o); c.materials.append(m); return o
def group(objs,loc,rot=(0,0,0),sc_=1):
    e=bpy.data.objects.new('grp',None); col().objects.link(e)
    for o in objs:
        if o.parent is None and o is not e: o.parent=e
    e.location=loc; e.rotation_euler=rot; e.scale=(sc_,)*3; return e
class Quads:
    """collects small oriented quads; each becomes one shell bead"""
    def __init__(s): s.v=[]; s.f=[]
    def add(s,p,nrm,sz):
        nrm=nrm.normalized(); t=nrm.orthogonal().normalized(); t=Matrix.Rotation(random.random()*6.28,3,nrm)@t; b=nrm.cross(t); k=len(s.v)
        for a,c in((-1,-1),(1,-1),(1,1),(-1,1)): s.v.append(p+(t*a+b*c)*sz/2)
        s.f.append((k,k+1,k+2,k+3))
    def leaf(s,p,d,nrm,L_,w):
        d=V(d).normalized(); sd=d.cross(V(nrm)).normalized()*w/2; k=len(s.v); p=V(p); s.v+=[p,p+d*L_*.45+sd,p+d*L_,p+d*L_*.45-sd]; s.f.append((k,k+1,k+2,k+3))
    def raw(s,m,nm='leaves'): return link(nm,mesh(nm,s.v,s.f),m,False)
    def inst(s,child):
        o=link('insts',mesh('insts',s.v,s.f),None,False); child.parent=o; o.instance_type='FACES'; o.use_instance_faces_scale=True; o.show_instancer_for_render=False; return o
    def beads(s,m=None):
        ring=[(.42,-.5),(.98,-.5),(1.05,0),(.98,.5),(.42,.5),(.36,0),(.42,-.5)]
        b=lathe('bead',[(r*.5,z*.36) for r,z in ring],10,m or M('shell')); o=link('beads',mesh('beads',s.v,s.f),None,False)
        b.parent=o; o.instance_type='FACES'; o.use_instance_faces_scale=True; o.show_instancer_for_render=False; return o
POT=[(0,0),(.05,.004),(.095,.035),(.115,.08),(.105,.12),(.070,.150),(.060,.165),(.085,.200),(.092,.204),(.080,.198),(.052,.165),(.060,.15),(.095,.12),(.103,.08),(.08,.035),(0,.012)]
ANVIL=[(0,.075),(.017,.074),(.020,.060),(.018,.036),(.024,.024),(.046,.018),(.052,.008),(.046,-.004),(0,-.012)]
def light(kind,loc,to,en,c,size,ang=.6):
    d=bpy.data.lights.new('l',kind); d.energy=en; d.color=c
    if kind=='SPOT': d.spot_size=ang; d.spot_blend=.85; d.shadow_soft_size=size
    elif kind=='SUN': d.angle=size
    elif kind=='POINT': d.shadow_soft_size=size
    else: d.size=size
    o=bpy.data.objects.new('l',d); col().objects.link(o); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
def world(stops,strength=1.):
    """vertical gradient sky: [(elevation -1..1, rgb)]"""
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links
    bg=next(x for x in n if x.type=='BACKGROUND'); bg.inputs[1].default_value=strength
    if len(stops)==1: bg.inputs[0].default_value=(*stops[0][1],1); return
    tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1; rr=n.new('ShaderNodeValToRGB'); e=rr.color_ramp.elements; rr.color_ramp.interpolation='B_SPLINE'
    st=[((a+1)/2,c) for a,c in stops]; e[0].position,e[0].color=st[0][0],(*st[0][1],1); e[1].position,e[1].color=st[-1][0],(*st[-1][1],1)
    for p,c in st[1:-1]: x=e.new(p); x.color=(*c,1)
    l.new(tc.outputs['Generated'],sp.inputs[0]); l.new(sp.outputs['Z'],mr.inputs[0]); l.new(mr.outputs[0],rr.inputs[0]); l.new(rr.outputs[0],bg.inputs[0])

# ---------- grave (used by scenes 1, 2, 5, 6, 7) ----------
GW,GL,GD=.52,1.5,.95; HY=.70
FS=0
def fz(x,y): return .022*N(x,y,FS,s=4)+.014*N(x,y,3+FS,s=13)+.006*N(x,y,7+FS,s=38)
def setfs(v):
    global FS; FS=v
def pit(top=True):
    surf('floor',300,820,lambda u,v:((u*2-1)*(GW+.05),(v*2-1)*(GL+.05),fz((u*2-1)*GW,(v*2-1)*GL)),M('soil'))
    wm=strata_mat(0,1)
    def side(ax,s):
        def fn(u,v):
            a=(u*2-1)*((GL if ax=='x' else GW)+.02); z=v*(GD+.02)-.03; d=.03*N(a,z,s*7,s=3)+.01*N(a,z,s*9,s=14)+.05*v
            return ((s*(GW+d),a,z) if ax=='x' else (a,s*(GL+d),z))
        surf('w',260 if ax=='x' else 100,90,fn,wm)
    for s in(1,-1): side('x',s); side('y',s)
    if top:
      for(x0,x1,y0,y1) in((GW+.03,3,-4,4),(-3,-GW-.03,-4,4),(-GW-.1,GW+.1,GL+.03,4),(-GW-.1,GW+.1,-4,-GL-.03)):
          surf('top',70,110,lambda u,v:(x0+(x1-x0)*u,y0+(y1-y0)*v,GD+.02*N(x0+(x1-x0)*u,y0+(y1-y0)*v,0,s=2)),M('top'))
def crumbs(n=420,skip=None):
    for _ in range(n):
        x,y=random.uniform(-GW,GW),random.uniform(-GL,GL)
        if skip and skip(x,y): continue
        ball((x,y,fz(x,y)+.003),random.uniform(.003,.013),M('soil') if random.random()<.7 else M('clay'),(1,random.uniform(.6,1),.6),True)
def torso(x,y):
    v=(y-(HY-.30))/.365; hw=.170*(1-.20*math.exp(-((v+.25)/.35)**2)); u=x/hw
    if abs(u)>=1.02 or abs(v)>=1: return 0
    return .118*(max(0,1-u*u)**.55)*(max(0,1-v**6)**.6)
def skeleton():
    b=M('bone'); sk=-.018; Hh=HY
    mt=lambda nm,els,res=.008,cv=None: meta(nm,els,b,res,cv,sk)
    for s in(1,-1):
        mt('hum',lng((s*.185,Hh-.02,.075),(s*.235,Hh-.31,.055),.0125))
        mt('rad',lng((s*.228,Hh-.335,.06),(s*.215,Hh-.57,.05),.0075)); mt('uln',lng((s*.250,Hh-.33,.05),(s*.243,Hh-.57,.045),.007))
        for k in range(5):  # hand: fanned metacarpals and fingers of different length
            fan=(k-2)*.085*s; L_=(.035,.060,.066,.060,.048)[k]*(1 if k else .9); a=V((s*.229+(k-2)*.0095*s,Hh-.600-(0 if k else -.012),.042)); d=V((math.sin(fan)+(s*-.45 if k==0 else 0),-math.cos(fan),-.05)).normalized()
            e=[]; p=a.copy()
            for ln,r in((L_,.0040),(L_*.62,.0036),(L_*.40,.0032)): e+=lng(p,p+d*ln,r,1.45,8); p=p+d*(ln+.010); d=(d+V((0,0,-.12))).normalized()
            mt('hand',e,.0042)
        mt('carp',[(V((s*.229+random.uniform(-.017,.017),Hh-.588+random.uniform(-.008,.008),.043)),.014,False) for _ in range(9)],.0045)
        mt('fem',lng((s*.095,Hh-.62,.075),(s*.085,Hh-1.03,.06),.0165,1.4))
        mt('tib',lng((s*.080,Hh-1.065,.06),(s*.078,Hh-1.40,.05),.0125,1.4)); mt('fib',lng((s*.112,Hh-1.075,.05),(s*.108,Hh-1.40,.045),.0062))
        mt('heel',[(V((s*.082,Hh-1.425,.040)),.040,False),(V((s*.086,Hh-1.440,.060)),.034,False)],.006)
        for k in range(5):
            a=V((s*(.066+.011*k),Hh-1.455,.060-.003*k)); d=V((s*.10*(k-1.2)/3,-.80,.22)).normalized(); mt('foot',lng(a,a+d*.062,.0045,1.4,7)+lng(a+d*.070,a+d*(.098-.004*k),.0038,1.35,5),.0045)
        mt('clav',lng((s*.02,Hh+.02,.125),(s*.17,Hh+.03,.10),.0075,1.4,14,.012))
    K=V((.010,Hh+.185,.098)); els=[(K+V((0,.055,-.012)),.120,False),(K+V((0,.030,.004)),.122,False),(K+V((0,-.010,.018)),.104,False),(K+V((0,-.045,.028)),.075,False),(K+V((0,-.076,.022)),.050,False)]
    for g in(1,-1): els+=[(K+V((g*.036,-.030,.040)),.044,False),(K+V((g*.026,.002,.052)),.046,False),(K+V((g*.022,-.066,.022)),.040,False),(K+V((g*.030,.040,.0)),.10,False)]
    cz=.080; cv=[(K+V((g*.027,-.022,cz)),.025,.055) for g in(1,-1)]+[(K+V((g*.005,-.050,cz-.008)),.014,.036) for g in(1,-1)]+[(K+V((0,-.058,cz-.014)),.010,.026)]
    cv+=[(K+V((g*.058,-.052,.040)),.026,.030) for g in(1,-1)]
    mt('skull',els,.0036,cv)
    mt('jaw',[(K+V((.040*math.sin(t),-.068-.046*math.cos(t),.004+.018*math.cos(t))),.023,False) for t in[-1.6+j*.2 for j in range(17)]],.0045)
    for oy,oz in((-.062,.038),(-.075,.032)):
        for j in range(11):
            t=-1.+j*.2; ball(K+V((.029*math.sin(t),oy-.030*math.cos(t),oz+sk+.010*math.cos(t))),.0038,b,(1,1.6,1.1))
    return K
def adult(K):
    surf('bs',90,130,lambda u,v:((lambda x,y:(x,y,fz(x,y)-.012+torso(x,y)*.93))((u*2-1)*.21,HY-.30+(v*2-1)*.385)),M('soil'))
    q=Quads(); rows=96
    for r in range(rows):
        y=HY+.050-.71*r/rows; x=-.185
        while x<.185:
            x+=.0070+random.random()*.0010; yy=y+.004*math.sin(x*30+r*.2)+random.gauss(0,.0007); h=torso(x,yy)
            if h<=.004 or noise.noise(V((x*11,yy*8,5)))+.35*noise.noise(V((x*40,yy*40,5)))>.40: continue
            e=.004; nn=V((torso(x-e,yy)-torso(x+e,yy),torso(x,yy-e)-torso(x,yy+e),2*e))
            for lay in range(2): q.add(V((x+random.gauss(0,.0008),yy,fz(x,yy)+h+.002+lay*.0022)),nn+V((random.gauss(0,.35),random.gauss(0,.35),0))*nn.length,.0084)
    for _ in range(3000):
        a=random.random()*6.28; d=abs(random.gauss(0,.09)); x=math.cos(a)*(.19+d); y=HY-.30+math.sin(a)*(.36+d)
        if abs(x)<GW-.02: q.add(V((x,y,fz(x,y)+.002)),V((random.gauss(0,.4),random.gauss(0,.4),1)),.0080)
    q.beads(); sh=M('shell')
    disc=[(0,.030),(.010,.028),(.013,.010),(.030,.007),(.052,.003),(.055,0),(.052,-.004),(0,-.004)]
    for s in(1,-1): lathe('horned',disc,48,sh,(s*.172,HY+.01,.135),(.1,s*.35,0))
    for s in(1,-1): lathe('ear',[(.008,-.003),(.030,-.003),(.032,0),(.030,.003),(.008,.003),(.008,-.003)],40,sh,(K.x+s*.088,K.y-.01,.045),(0,s*.5,0))
    lathe('bangle',[(.040+.007*math.cos(t),.011*math.sin(t)) for t in[i*6.2832/12 for i in range(13)]],56,sh,(.232,HY-.545,.052),(1.45,0,0))
    for _ in range(26):
        x=random.uniform(-.12,.12); y=HY-.05-random.random()*.36
        lathe('I',[(0,-.012),(.0046,-.012),(.0046,-.009),(.0026,-.007),(.0026,.007),(.0046,.009),(.0046,.012),(0,.012)],12,sh,(x,y,fz(x,y)+torso(x,y)+.008),(1.57,random.gauss(0,.2),random.random()*3))
    p=M('pot'); h=HY
    lathe('p1',POT,72,p,(.34,h-1.22,.03),(.35,.5,0),1.); lathe('p2',POT,72,p,(-.36,h-.80,.05),(-1.2,.2,.5),.86); lathe('p3',POT,72,p,(.33,h-1.62,.02),(.1,-.2,0),1.12); lathe('p4',POT,72,M('clay'),(-.30,h-1.78,.04),(1.1,.3,1),.95)
AN=V((-.225,HY-1.415,.052)); DISH=V((-.325,HY-1.30,.02))
def tools(m=1.):
    lathe('anvil',ANVIL,64,M('clay'),AN,(-.12,1.22,.55),1.15*m)
    lathe('dish',[(0,0),(.03,.004),(.052,.018),(.058,.030),(.054,.030),(.03,.010),(0,.006)],48,M('shell'),DISH,(.15,.1,0))
    for d in((-.014,.006),(.017,-.010)): ball(DISH+V((d[0],d[1],.026)),.0165,M('shell'),(1.25,.85,.62))
def grave_light(k=1.):
    light('SPOT',(-1.15,1.75,2.5),(0,HY-.28,0),330*k,(1,.82,.60),.10,.62)
    light('SPOT',(.9,-1.5,2.6),(-.05,HY-1.25,0),60*k,(1,.72,.48),.2,.62)
    light('AREA',(0,-2.6,2.6),(0,0,0),9*k,(.45,.62,1),2.); world([(0,(.01,.014,.025))],.6)

# ---------- renderer ----------
def setup(spp=20,exposure=.45,look='AgX - Medium High Contrast',bounces=4):
    sc=bpy.context.scene; c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); col().objects.link(o); sc.camera=o; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_end=5000; c.clip_start=.005
    r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y,r.resolution_percentage=W,H,100; r.use_persistent_data=True
    y=sc.cycles; y.device='CPU'; y.samples=spp; y.use_denoising=True; y.max_bounces=bounces; y.use_adaptive_sampling=True
    sc.view_settings.view_transform='AgX'; sc.view_settings.look=look; sc.view_settings.exposure=exposure
def setcam(c):
    loc,tgt,lens=c[:3]; o=bpy.context.scene.camera; o.location=loc; q=(V(tgt)-V(loc)).to_track_quat('-Z','Y'); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.data.lens=lens
    R=np.array(q.to_matrix()); return R,np.array(loc,float),lens/36*H
def _shoot(path): 
    bpy.context.scene.render.filepath=path; so=os.dup(1); dn=os.open(os.devnull,os.O_WRONLY); os.dup2(dn,1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(so,1); os.close(so); os.close(dn)
def read_exr(p,ch=3):
    """uncompressed float32 scanline EXR with channels stored B,G,R"""
    row=8+ch*W*4; d=np.fromfile(p,np.uint8)[-H*row:].reshape(H,row)[:,8:]; a=np.frombuffer(d.tobytes(),np.float32).reshape(H,ch,W); return a[:,::-1].transpose(0,2,1)
def ease(t): t=min(1,max(0,t)); return t*t*(3-2*t)
FR=os.environ.get('KPD_FR','')   # optional sub-folder for frames, so a retimed pass never overwrites an earlier one
def real_len(name,d):
    """seconds the shot lasts in timing.json, or its native length when there is no recording yet"""
    import timeline as tl
    if not FR or not os.path.exists(f'{tl.HERE}/timing.json'): return d
    n=next((n for n,L in tl.SHOTS.items() if name in[x for x,_ in L]),None)
    if n is None: return d
    s=next(x for x in tl.timeline()['scenes'] if x['scene']==n); return d*(s['end']-s['start'])/sum(x for _,x in tl.SHOTS[n])
class Shot:
    def __init__(s,name,cam,dur,keys,spp=20,tol=.012,extra=()): s.name,s.cam,s.dur,s.n,s.spp,s.tol,s.extra=name,cam,real_len({'s2a0':'s2a1','s2c0':'s2c1'}.get(name,name),dur),keys,spp,tol,extra; s.dir=f'{OUT}/{name}'; os.makedirs(f'{s.dir}/{FR}',exist_ok=True)
    def kt(s): return ([i/(s.n-1) for i in range(s.n)] if s.n>1 else [0.])+list(s.extra)   # extra keys where the camera swings fast
    def render_keys(s,pct=100,only=None):
        sc=bpy.context.scene; sc.render.resolution_percentage=pct; sc.cycles.samples=s.spp; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_depth='16'
        for i,t in enumerate(s.kt()):
            if only is not None and i not in only: continue
            p=f'{s.dir}/key{i}.png'
            if os.path.exists(p) and pct==100: continue
            t0=time.time(); setcam(s.cam(t)); _shoot(p if pct==100 else f'{s.dir}/test{i}.png'); print(s.name,'key',i,round(time.time()-t0,1),'s',flush=True)
        sc.render.resolution_percentage=100
    def pos_mode(s):
        sc=bpy.context.scene; m=bpy.data.materials.new('pos'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
        g=n.new('ShaderNodeNewGeometry'); a=n.new('ShaderNodeVectorMath'); a.inputs[1].default_value=(500,500,500); e=n.new('ShaderNodeEmission'); o=n.new('ShaderNodeOutputMaterial')
        l.new(g.outputs['Position'],a.inputs[0]); l.new(a.outputs[0],e.inputs[0]); l.new(e.outputs[0],o.inputs[0])
        bpy.context.view_layer.material_override=m
        y=sc.cycles; y.samples=1; y.use_denoising=False; y.use_adaptive_sampling=False; y.max_bounces=0; y.pixel_filter_type='BOX'; y.filter_width=.01; y.sample_clamp_direct=0
        if sc.world: sc.world=None
        sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.view_settings.exposure=0
        sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='32'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.exr_codec='NONE'
        uu,vv=np.meshgrid(np.arange(W)+.5,np.arange(H)+.5); s.uv=(uu.astype(np.float32),vv.astype(np.float32))
    def pos(s,c):
        R,L,f=setcam(c); p='/dev/shm/kpd_%d.exr'%os.getpid(); _shoot(p); a=read_exr(p)-500
        sky=a[:,:,0]<-499
        d=np.stack([(s.uv[0]-W/2)/f,-(s.uv[1]-H/2)/f,-np.ones((H,W),np.float32)],-1)@R.T.astype(np.float32); far=L.astype(np.float32)+d*2000
        a[sky]=far[sky]; return a,(R,L,f),sky
    def load_keys(s):
        s.K=[]
        for i,t in enumerate(s.kt()):
            im=cv2.imread(f'{s.dir}/key{i}.png',cv2.IMREAD_COLOR|cv2.IMREAD_ANYDEPTH).astype(np.float32)/65535
            P,C,_=s.pos(s.cam(t)); s.K.append((t,im,P,C))
    def frame(s,t,jit=None):
        P,C,sky=s.pos(s.cam(t)); z=np.linalg.norm(P-C[1].astype(np.float32),axis=-1); acc=np.zeros((H,W,3),np.float32); ws=np.zeros((H,W),np.float32)+1e-9
        gap=1/(max(1,s.n-1)); ks=sorted(k[0] for k in s.K); J=jit(P,z,sky) if jit is not None else None
        for kt,im,KP,(R,L,f) in s.K:
            lo=max((q for q in ks if q<kt),default=kt-gap); hi=min((q for q in ks if q>kt),default=kt+gap); w=max(0,min((t-lo)/(kt-lo),(hi-t)/(hi-kt)))+(2e-3 if abs(t-kt)<2.1*gap else 1e-5)
            q=(P-L.astype(np.float32))@R.astype(np.float32); zz=np.maximum(-q[:,:,2],1e-4); x=W/2+f*q[:,:,0]/zz-.5; y=H/2-f*q[:,:,1]/zz-.5
            x=x.astype(np.float32); y=y.astype(np.float32)
            if jit is not None: x,y=x+J[0],y+J[1]
            kp=cv2.remap(KP,x,y,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE); er=np.linalg.norm(kp-P,axis=-1)/(z*s.tol)
            inb=((x>-1)&(x<W)&(y>-1)&(y<H)); ww=w*np.where(inb,1/(1+er**4),1e-7); ww=cv2.GaussianBlur(ww.astype(np.float32),(0,0),.8)+1e-9
            acc+=cv2.remap(im,x,y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)*ww[:,:,None]; ws+=ww
        return np.clip(acc/ws[:,:,None],0,1),P,C,sky
    def project(s,pts,C):
        R,L,f=C; q=(np.asarray(pts)-L)@R; z=-q[:,2]; zz=np.maximum(z,1e-3); return W/2+f*q[:,0]/zz,H/2-f*q[:,1]/zz,z
    def frames(s,fx=None,jit=None,rng=None):
        n=round(s.dur*FPS); s.pos_mode(); s.load_keys(); t0=time.time(); done=0
        for i in (rng or range(n)):
            p=f'{s.dir}/{FR}f{i:04d}.jpg'
            if os.path.exists(p): continue
            t=i/max(1,n-1); im,P,C,sky=s.frame(t,(lambda P,z,sk,q=i/FPS:jit(P,z,sk,q)) if jit else None)
            if fx: im=fx(im,P,C,sky,t,i/FPS,s)
            cv2.imwrite(p,(np.clip(im,0,1)*255+np.random.rand(H,W,1)*.9).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,96]); done+=1
        print(s.name,'frames',done,'avg',round((time.time()-t0)/max(1,done),2),'s',flush=True)

# ---------- post effects ----------
class Dust:
    def __init__(s,n,box,size=.0022,col=(.62,.80,1.),gain=.55,drift=(.012,.02,.03),seed=3):
        g=np.random.RandomState(seed); s.lo,s.hi=np.array(box[0],float),np.array(box[1],float); s.p=g.rand(n,3); s.ph=g.rand(n,3)*6.28; s.sz=size*(.4+g.rand(n)**2*1.8); s.col=np.array(col,np.float32); s.gain,s.dr=gain,np.array(drift)
    def __call__(s,im,P,C,shot,sec,lit=None):
        w=(s.p+s.dr*sec/(s.hi-s.lo)+.015*np.sin(sec*.5+s.ph))%1; p=s.lo+w*(s.hi-s.lo); x,y,z=shot.project(p,C); lay=np.zeros((H,W),np.float32)
        d=np.linalg.norm(p-C[1],axis=1); tw=.6+.4*np.sin(sec*1.3+s.ph[:,0])
        for i in np.where((z>.02)&(x>2)&(x<W-3)&(y>2)&(y<H-3))[0]:
            if np.linalg.norm(P[int(y[i]),int(x[i])]-C[1])<d[i]: continue
            r=max(1.,C[2]*s.sz[i]/z[i]); a=tw[i]*min(1,3/r)*(lit(p[i]) if lit else 1); cv2.circle(lay,(int(x[i]*8),int(y[i]*8)),int(r*8),float(a),-1,cv2.LINE_AA,3)
        lay=cv2.GaussianBlur(lay,(0,0),2.2); return im+lay[:,:,None]*s.col*s.gain
def bloom(im,th=.72,k=.55,sig=22):
    b=np.maximum(im-th,0); sm=cv2.resize(b,(W//4,H//4),interpolation=cv2.INTER_AREA); return im+cv2.resize(cv2.GaussianBlur(sm,(0,0),sig/4)+.6*cv2.GaussianBlur(sm,(0,0),sig),(W,H))*k
_vig=None
def vignette(im,k=.42):
    global _vig
    if _vig is None: y,x=np.mgrid[0:H,0:W]; _vig=np.clip(((x/W-.5)**2*1.5+(y/H-.5)**2*1.35)*2,0,1).astype(np.float32)[:,:,None]
    return im*(1-k*_vig)
def noise2(sec,sc=90,seed=0,oct_=2):
    out=np.zeros((H,W),np.float32)
    for o in range(oct_):
        s_=sc/2**o; g=lambda k:cv2.resize(np.random.RandomState(seed+o*97+k).rand(int(H/s_)+3,int(W/s_)+3).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); k=int(sec); a=sec-k; out+=(g(k)*(1-a)+g(k+1)*a-.5)/2**o
    return out

def ripple(P,z,sky,sec,lvl=0.,amp=.020,sc=.8):
    """moves water pixels only; amplitude shrinks with distance"""
    m=cv2.GaussianBlur(((np.abs(P[:,:,2]-lvl)<.03)&~sky).astype(np.float32),(0,0),1.5); f=1500/np.maximum(z,1.); u=P[:,:,0]/sc; v=P[:,:,1]/(sc*1.6)
    a=np.sin(u*2.1+v*3.3+sec*1.9)+np.sin(u*-3.7+v*2.2-sec*1.5+1)+.6*np.sin(u*6.1+v*5.7+sec*2.7); b=np.sin(v*4.1+sec*1.7)+np.sin(u*1.7-v*5.9+sec*2.3+2)
    k=np.minimum(amp*f,7)*m; return (a*k*.5).astype(np.float32),(b*k*.35).astype(np.float32)
_nt=None
def world_noise(P,sc):
    """0..1 noise fixed to world x,y"""
    global _nt
    if _nt is None:
        g=np.random.RandomState(1); _nt=sum(cv2.resize(g.rand(n,n).astype(np.float32),(1024,1024),interpolation=cv2.INTER_CUBIC)*w for n,w in((8,.5),(24,.28),(80,.15),(240,.07)))
    return cv2.remap(_nt,((P[:,:,0]*sc+40)%1*1024).astype(np.float32),((P[:,:,1]*sc+40)%1*1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def base(name,sec): return cv2.imread(f'{OUT}/{name}/{FR}f{round(sec*FPS):04d}.jpg').astype(np.float32)/255
# ---------- people ----------
SKIN=((.20,.095,.050),(.30,.150,.085),5,.55,.10,60); HAIR=((.006,.005,.004),(.022,.016,.012),14,.45,.6,120); CLOTH=((.026,.024,.026),(.078,.066,.062),12,.95,.6,150); HEM=((.42,.33,.20),(.62,.51,.34),14,.95,.6,150)
from mathutils.bvhtree import BVHTree
def figure(pose='stand',child=False,beads=True,seed=1):
    """stylised person facing +y; adults are about 1.54 m tall"""
    random.seed(seed); before=set(col().objects)
    for k,v in(('skin',SKIN),('hair',HAIR),('cloth',CLOTH),('hem',HEM)):
        if k not in _mats: _mats[k]=mat(k,*v)
    sk,hr,cl,sh=_mats['skin'],_mats['hair'],_mats['cloth'],M('shell'); b0=.88 if pose=='stand' else .12; lean=.0 if pose=='stand' else .06; ch=child
    y=lambda z:lean*max(0,(z-b0)/.4)**1.2
    T=[]
    for x,r in((-.072,.074),(0,.078),(.072,.074)): T+=limb((x*(1.12),0,b0),(x*.80,y(b0+.17),b0+.17),r*1.06,r*.90)+limb((x*.80,y(b0+.17),b0+.17),(x*1.10,y(b0+.36),b0+.36),r*.90,r*1.02)
    T+=limb((-.140,y(b0+.40),b0+.395),(.140,y(b0+.40),b0+.395),.047,.047)+limb((-.10,y(b0+.43),b0+.425),(.10,y(b0+.43),b0+.425),.036,.036)
    tor=meta('torso',T,sk,.010,rough=0)
    hs=1.34 if ch else 1.; zn=b0+.43; yn=y(zn); hd=V((0,yn+.012,zn+.125*(.80+.20*hs)+.02)); tilt=.028 if pose=='sit' else 0
    meta('neck',limb((0,yn,zn-.02),(0,yn+.012+tilt*.5,hd.z-.03),.045,.041),sk,.008,rough=0)
    hd=hd+V((0,tilt,-tilt*.3)); hr_=.083*hs
    meta('head',[(hd,hr_*1.72),(hd+V((0,.030,-.030))*hs,hr_*1.45),(hd+V((0,-.018,.012))*hs,hr_*1.62)],sk,.008,rough=0)
    HB=[(hd+V((0,-.020,.020))*hs,hr_*1.98),(hd+V((0,-.034,-.012))*hs,hr_*1.74)]+[(hd+V((g*.045,-.012,-.020))*hs,hr_*1.10) for g in(1,-1)]
    if not ch: HB+=[(hd+V((.0,-.088,.092)),.082),(hd+V((.020,-.100,.106)),.064),(hd+V((-.018,-.104,.086)),.066)]
    meta('hair',HB,hr,.007,rough=.0016,rs=48)
    for g in(1,-1):
        meta('ear',[(hd+V((g*.083*hs,.004,-.012)),.024*hs*1.3)],sk,.006,rough=0)
        if not ch: lathe('ed',[(.008,-.003),(.026,-.003),(.028,0),(.026,.003),(.008,.003),(.008,-.003)],36,sh,hd+V((g*.096,-.006,-.050)),(0,1.35*g,.3*g))
        S=V((g*.170,y(b0+.40),b0+.385))
        if pose=='stand': E=V((g*.222,-.045+.05*g,b0+.135)); Wr=V((g*.226,.045+.10*g,b0-.085)); Hn=Wr+V((g*-.004,.028,-.065))
        else: E=V((g*.232,.135,b0+.165)); Wr=V((g*.105,.300,b0+.120)); Hn=V((g*.076,.345,b0+.135))
        meta('arm',limb(S,E,.041,.031)+limb(E,Wr,.031,.021)+limb(Wr,Hn,.023,.024)+[e_ for f_ in range(4) for e_ in limb(Hn+V((0,(f_-1.5)*.014,0)) if pose=='stand' else Hn+V((0,0,(f_-1.5)*.014)),(Hn+V((-.006*g,(f_-1.5)*.017+.014,-.070+.006*abs(f_-1.5)))) if pose=='stand' else Hn+V((-g*.050,.018,(f_-1.5)*.015)),.0085,.0070)],sk,.006,rough=0)
        if pose=='stand':
            K=V((g*.080,.02-.07*g,.46)); A=V((g*.075,-.02-.16*g,.085+(.03 if g>0 else 0))); meta('leg',limb((g*.085,0,.80),K,.066,.045)+limb(K,A,.046,.026)+limb(A,A+V((g*.012,.13,-.050)),.030,.020),sk,.009,rough=0)
        else:
            K=V((g*.335,.225,.085)); meta('leg',limb((g*.090,.02,.10),K,.080,.052)+limb(K,(g*-.03,.370,.055),.050,.030),cl,.010,rough=0)
        if not ch: lathe('hd',[(0,.026),(.009,.024),(.012,.009),(.028,.006),(.046,.003),(.049,0),(.046,-.004),(0,-.004)],40,sh,(g*.145,y(b0+.44)-.040,b0+.440),(.85,g*.30,0))
        if g<0 or ch: lathe('bg',[(.031+.006*math.cos(t),.010*math.sin(t)) for t in[i*6.2832/12 for i in range(13)]],44,sh,Wr+(E-Wr)*.10,(E-Wr).to_track_quat('Z','Y').to_euler())
    # wrapped cloth
    if pose=='stand': sk_=lambda a,v:(math.cos(a)*(.150+.055*(1-v)+.010*math.sin(a*13+2*N(a,v*.4,1,s=1.4))*(1-v)),math.sin(a)*(.122+.085*(1-v)+.010*math.sin(a*11+1+2*N(a,v*.4,5,s=1.4))*(1-v)),.50+.375*v+.012*math.sin(a*3)*(1-v))
    else:  # full skirt spread over crossed legs down to the ground
        def sk_(a,v):
            w=(1-v)**.62; c,q=math.cos(a),math.sin(a); f=1+.050*math.sin(a*15+2.5*N(c*2,q*2,1,s=1.2))*(1-v)**.5+.05*N(c*2,q*2,7,s=1.); return (c*(.150+.295*w)*f,q*(.120+.215*w)*f+.115*w,(b0+.075)*(1-(1-v)**1.75)*1.0-.012)
    hm=.115 if pose=='stand' else .10
    for nm,v0,v1,m_ in(('skirt',hm*1.5,1,cl),('hem1',hm*.55,hm*1.5,_mats['hem']),('hem0',-.0,hm*.55,cl)): surf(nm,260,60 if nm=='skirt' else 10,lambda u,v:sk_(u*6.2832,v0+(v1-v0)*v),m_)
    if beads:
        me=tor.data; bv=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]); q=Quads(); z=b0-.075; top=b0+(.432 if not ch else .40); st=.0084*(1 if not ch else 1.5)
        while z<top:
            a=0; yy=y(z)
            while a<6.2832:
                a+=st/(.17 if abs(math.cos(a))<.7 else .12)*.92; zz=z+.004*math.sin(a*5+z*20)+random.gauss(0,.0005); d=V((math.cos(a),math.sin(a),0)); h=bv.ray_cast(V((0,yy,zz))+d*.6,-d,.6)
                if h[0] is None: continue
                if zz>b0+.34 and abs(h[0].x)>.150: continue
                q.add(h[0]+h[1]*(.004+.034*min(1,max(0,(b0+.075-z)/.12))),h[1]+V((random.gauss(0,.22),random.gauss(0,.22),random.gauss(0,.22))),st*1.17)
            z+=st*.90
        fb=q.beads(); fb['pts']=len(q.f); GL_PTS.append([tuple(sum((q.v[f[i]] for i in range(4)),V())/4) for f in q.f[::9]])
    return [o for o in col().objects if o not in before]
GL_PTS=[]
class Glints:
    """tiny star flashes on beads that face the light"""
    def __init__(s,pts,seed=4,rate=2.1,size=17,gain=1.,col=(.78,.93,1.)): g=np.random.RandomState(seed); s.p=np.asarray(pts); n=len(s.p); s.ph=g.rand(n)*6.28; s.f=rate*(.5+g.rand(n)); s.sz=size*(.4+g.rand(n)**3*1.5); s.g=gain; s.c=np.array(col,np.float32)
    def __call__(s,im,P,C,shot,sec):
        x,y,z=shot.project(s.p,C); d=np.linalg.norm(s.p-C[1],axis=1); a=np.maximum(0,np.sin(sec*s.f+s.ph)-.93)/.07; lay=np.zeros((H,W),np.float32)
        for i in np.where((a>.05)&(x>30)&(x<W-30)&(y>30)&(y<H-30))[0]:
            if np.linalg.norm(P[int(y[i]),int(x[i])]-C[1])<d[i]-.03: continue
            L_=s.sz[i]*a[i]; u,v=int(x[i]),int(y[i]); cv2.line(lay,(int(u-L_),v),(int(u+L_),v),float(a[i])*.8,1,cv2.LINE_AA); cv2.line(lay,(u,int(v-L_)),(u,int(v+L_)),float(a[i])*.8,1,cv2.LINE_AA); cv2.circle(lay,(u,v),3,float(a[i]),-1,cv2.LINE_AA)
        lay=cv2.GaussianBlur(lay,(0,0),1.)+1.6*cv2.GaussianBlur(lay,(0,0),5); return im+lay[:,:,None]*s.c*s.g
class Smoke:
    def __init__(s,src,n=26,rise=1.1,life=7.,r0=.12,r1=1.0,col=(.75,.78,.82),a=.13,wind=(.35,0,0),seed=2): g=np.random.RandomState(seed); s.src=np.array(src,float); s.o=g.rand(n); s.j=g.randn(n,3); s.n,s.rise,s.life,s.r0,s.r1,s.c,s.a,s.w=n,rise,life,r0,r1,np.array(col,np.float32),a,np.array(wind)
    def __call__(s,im,P,C,shot,sec):
        u=(sec/s.life+s.o)%1; T=u*s.life; p=s.src+s.j*np.array([.10,.10,.03])*(1+3*u[:,None])+s.w*(T[:,None]**1.35)*.5+np.array([0,0,1.])*(s.rise*T[:,None]); x,y,z=shot.project(p,C); lay=np.zeros((H//4,W//4),np.float32); d=np.linalg.norm(P[::4,::4]-C[1].astype(np.float32),axis=-1)
        for i in range(s.n):
            r=C[2]*(s.r0+(s.r1-s.r0)*u[i])/z[i]/4; t=np.zeros_like(lay); cv2.circle(t,(int(x[i]/4),int(y[i]/4)),max(1,int(r*.6)),1.,-1); t=cv2.GaussianBlur(t,(0,0),max(1.,r*.38)); lay+=t*s.a*math.sin(math.pi*min(1,u[i]*1.05))**.7*(d>z[i]-.4)
        lay=np.clip(cv2.resize(lay,(W,H),interpolation=cv2.INTER_CUBIC),0,.8)[:,:,None]; return im*(1-lay)+s.c*lay

def main(shot,fx=None,jit=None):
    a=sys.argv[-1] if sys.argv[-1] in('keys','frames','all') else 'test'
    if a=='test': shot.render_keys(int(sys.argv[-2]),[int(x) for x in sys.argv[-1].split(',')])
    if a in('keys','all'): shot.render_keys()
    if a in('frames','all'): shot.frames(fx,jit)
