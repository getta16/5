"""Scene 1: burial 15 in the excavation pit. usage: s1_grave.py out.png [scale%] [samples]"""
import bpy, math, random, sys, time
from mathutils import Vector, noise, Matrix
out=sys.argv[1]; pct=int(sys.argv[2]) if len(sys.argv)>2 else 50; spp=int(sys.argv[3]) if len(sys.argv)>3 else 32
random.seed(15)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
def link(name,me,mat=None,smooth=True):
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth and hasattr(me,'polygons'): me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def mesh(name,v,f):
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update(); return m
def mat(name,c1,c2,scale=6,rough=.8,bump=.3,bscale=40,detail=8,sss=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=rough
    tc=n.new('ShaderNodeTexCoord'); t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=detail
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(*c1,1); r.color_ramp.elements[1].color=(*c2,1)
    r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65
    l.new(tc.outputs['Object'],t.inputs['Vector']); l.new(t.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color'])
    t2=n.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value=bscale; t2.inputs['Detail'].default_value=6
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.018
    l.new(tc.outputs['Object'],t2.inputs['Vector']); l.new(t2.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal'])
    return m
soil=mat('ochre',(.085,.022,.013),(.24,.062,.032),7,.97,1.,75)
bone=mat('bone',(.27,.10,.05),(.66,.50,.34),7,.78,.75,70)
shell=mat('shell',(.80,.70,.55),(.97,.93,.84),30,.28,.05,80)
pot=mat('pot',(.035,.022,.016),(.16,.075,.04),7,.32,.35,90)
clay=mat('clay',(.30,.20,.13),(.46,.33,.22),8,.85,.4,60)
top=mat('top',(.20,.15,.10),(.36,.28,.19),4,.95,.7,30)
# layered wall
wall=mat('wall',(.2,.15,.1),(.4,.3,.2),4,.95,.9,35); n=wall.node_tree.nodes; l=wall.node_tree.links
b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); tc=next(x for x in n if x.type=='TEX_COORD')
sep=n.new('ShaderNodeSeparateXYZ'); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2
ma=n.new('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.16
rr=n.new('ShaderNodeValToRGB'); e=rr.color_ramp.elements
stops=[(0,(.22,.06,.03)),(.12,(.25,.09,.05)),(.2,(.17,.12,.08)),(.34,(.42,.37,.30)),(.40,(.15,.10,.07)),(.55,(.30,.21,.13)),(.63,(.50,.45,.38)),(.69,(.19,.13,.09)),(.85,(.28,.20,.13)),(1,(.20,.15,.10))]
e[0].position,e[0].color=stops[0][0],(*stops[0][1],1); e[1].position,e[1].color=1,(*stops[-1][1],1)
for p,c in stops[1:-1]: x=e.new(p); x.color=(*c,1)
l.new(tc.outputs['Object'],sep.inputs[0]); l.new(tc.outputs['Object'],nz.inputs['Vector'])
l.new(nz.outputs[0],ma.inputs[0]); l.new(sep.outputs['Z'],ma.inputs[2]); l.new(ma.outputs[0],rr.inputs[0]); l.new(rr.outputs[0],b.inputs['Base Color'])
# grids
def grid(nu,nv,fn):
    v=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
    f=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    return v,f
N=lambda *p,s=3.:noise.fractal(Vector(p)*s,1,2,5)
W,L,D=.52,1.5,.95
fz=lambda x,y:.022*N(x,y,0,s=4)+.014*N(x,y,3,s=13)+.006*N(x,y,7,s=38)
link('floor',mesh('floor',*grid(300,820,lambda u,v:((u*2-1)*(W+.05),(v*2-1)*(L+.05),fz((u*2-1)*W,(v*2-1)*L)))),soil)
def side(ax,s):
    def fn(u,v):
        a=(u*2-1)*((L if ax=='x' else W)+.02); z=v*(D+.02)-.03; d=.03*N(a,z,s*7,s=3)+.01*N(a,z,s*9,s=14)+.05*v
        return ((s*(W+d),a,z) if ax=='x' else (a,s*(L+d),z))
    link('w',mesh('w',*grid(260 if ax=='x' else 100,90,fn)),wall)
for s in(1,-1): side('x',s); side('y',s)
for (x0,x1,y0,y1) in((W+.03,3,-4,4),(-3,-W-.03,-4,4),(-W-.1,W+.1,L+.03,4),(-W-.1,W+.1,-4,-L-.03)):
    link('top',mesh('top',*grid(70,110,lambda u,v:(x0+(x1-x0)*u,y0+(y1-y0)*v,D+.02*N(x0+(x1-x0)*u,y0+(y1-y0)*v,0,s=2)))),top)
# metaball bones
SINK=-.018
def meta(name,els,m,res=.008,carve=None):
    mb=bpy.data.metaballs.new(name); mb.resolution=res; mb.render_resolution=res; mb.threshold=.6
    for (p,r,neg) in els:
        q=mb.elements.new(); q.co=p; q.radius=r; q.use_negative=neg
    o=bpy.data.objects.new(name,mb); col.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); 
    for v in me.vertices:
        c=v.co; k=1
        if carve:
            for q,r,dp in carve:
                d=(c-q).length
                if d<r: c.z-=dp*(1-(d/r)**2)**.6
        v.co=c+v.normal*(.0022*noise.fractal(c*45,1,2,4))+Vector((0,0,SINK))
    return link(name,me,m)
def lng(a,b,r,k=1.35,n=22,bow=.0):
    a,b=Vector(a),Vector(b); els=[]
    n=max(n,int((b-a).length/(r*.8)))
    for i in range(n+1):
        t=i/n; p=a.lerp(b,t); p.z+=bow*math.sin(math.pi*t); w=1+(k-1)*(abs(2*t-1)**5); els.append((p,r*w*1.75,False))
    side=(b-a).normalized().cross(Vector((0,0,1)))*r*.8
    for e in(a,b): els+= [(e+side,r*2.1,False),(e-side,r*2.1,False)]
    return els
H=.70 # shoulder y
for s in(1,-1):
    i='R' if s<0 else 'L'
    meta('hum'+i,lng((s*.185,H-.02,.075),(s*.235,H-.31,.055),.0125),bone)
    meta('rad'+i,lng((s*.228,H-.335,.06),(s*.215,H-.57,.05),.0075),bone); meta('uln'+i,lng((s*.250,H-.33,.05),(s*.243,H-.57,.045),.007),bone)
    for k in range(5):
        a=Vector((s*(.200+.013*k),H-.59,.04)); d=Vector((s*(.004*k-.008),-1,0)).normalized()
        meta('hand',[x for q in range(3) for x in lng(a+d*(.055*q),a+d*(.055*q+.045),.0042,1.4,5)],bone,.005)
    meta('fem'+i,lng((s*.095,H-.62,.075),(s*.085,H-1.03,.06),.0165,1.4),bone)
    meta('tib'+i,lng((s*.080,H-1.065,.06),(s*.078,H-1.40,.05),.0125,1.4),bone); meta('fib'+i,lng((s*.112,H-1.075,.05),(s*.108,H-1.40,.045),.0062),bone)
    for k in range(5):
        a=Vector((s*(.062+.013*k),H-1.44,.055)); d=Vector((s*.12*(k-1.5)/3,-.75,.35 if k<3 else .2)).normalized()
        meta('foot',lng(a,a+d*.075,.005,1.5,7)+lng(a+d*.082,a+d*.115,.0042,1.4,5),bone,.005)
    meta('clav'+i,lng((s*.02,H+.02,.125),(s*.17,H+.03,.10),.0075,1.4,14,.012),bone)
# skull, face up, slightly turned
K=Vector((.010,H+.185,.098)); els=[(K+Vector((0,.050,-.006)),.128,False),(K+Vector((0,.005,.002)),.130,False),(K+Vector((0,-.030,.022)),.105,False),(K+Vector((0,-.062,.026)),.075,False),(K+Vector((0,-.082,.020)),.055,False)]
for sg in(1,-1): els+=[(K+Vector((sg*.040,-.040,.040)),.052,False),(K+Vector((sg*.034,-.004,.055)),.050,False),(K+Vector((sg*.030,-.070,.020)),.045,False)]
cz=.082
cv=[(K+Vector((sg*.031,-.030,cz)),.029,.062) for sg in(1,-1)]+[(K+Vector((sg*.006,-.058,cz-.006)),.016,.040) for sg in(1,-1)]+[(K+Vector((0,-.066,cz-.012)),.012,.03)]
meta('skull',els,bone,.0038,cv)
meta('jaw',[(K+Vector((.047*math.sin(t),-.068-.052*math.cos(t),.004+.020*math.cos(t))),.026,False) for t in[-1.6+j*.2 for j in range(17)]],bone,.0045)
for ro,(oy,oz) in enumerate(((-.060,.040),(-.074,.034))):
    for j in range(11):
        t=-1.+j*.2; bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=.0043,location=K+Vector((.034*math.sin(t),oy-.034*math.cos(t),oz+SINK+.010*math.cos(t)))); o=bpy.context.object; o.data.materials.append(bone); o.scale=(1,1.6,1.1)
# torso mound + bead cloth
def torso(x,y):
    v=(y-(H-.30))/.365; hw=.170*(1-.20*math.exp(-((v+.25)/.35)**2)); u=x/hw
    if abs(u)>=1.02 or abs(v)>=1: return 0
    return .118*(max(0,1-u*u)**.55)*(max(0,1-v**6)**.6)
link('bodysoil',mesh('bs',*grid(90,130,lambda u,v:((lambda x,y:(x,y,fz(x,y)-.012+torso(x,y)*.93))((u*2-1)*.21,H-.30+(v*2-1)*.385)))),soil)
bv,bf=[],[]
def quad(p,nrm,sz):
    nrm=nrm.normalized(); t=nrm.orthogonal().normalized(); t=Matrix.Rotation(random.random()*6.28,3,nrm)@t; b2=nrm.cross(t); k=len(bv)
    for a,b_ in((-1,-1),(1,-1),(1,1),(-1,1)): bv.append(p+(t*a+b2*b_)*sz/2)
    bf.append((k,k+1,k+2,k+3))
rows=96
for r in range(rows):
    y=H+.050-.71*r/rows
    x=-.185
    while x<.185:
        x+=.0070+random.random()*.0010; yy=y+.004*math.sin(x*30+r*.2)+random.gauss(0,.0007)
        h=torso(x,yy)
        if h<=.004 or noise.noise(Vector((x*11,yy*8,5)))+.35*noise.noise(Vector((x*40,yy*40,5)))>.40: continue
        e=.004; nn=Vector((torso(x-e,yy)-torso(x+e,yy),torso(x,yy-e)-torso(x,yy+e),2*e))
        for lay in range(2):
            quad(Vector((x+random.gauss(0,.0008),yy,fz(x,yy)+h+.002+lay*.0022)),nn+Vector((random.gauss(0,.35),random.gauss(0,.35),0))*nn.length,.0084)
nb=len(bf)
for _ in range(3000):  # scattered beads on the soil
    a=random.random()*6.28; q=abs(random.gauss(0,.09)); x=math.cos(a)*(.19+q); y=H-.30+math.sin(a)*(.36+q)
    if abs(x)<W-.02: quad(Vector((x,y,fz(x,y)+.002)),Vector((random.gauss(0,.4),random.gauss(0,.4),1)),.0080)
def lathe(name,prof,seg,m,loc,rot=(0,0,0),sc_=1):
    v=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for r,z in prof for i in range(seg)]
    f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    o=link(name,mesh(name,v,f),m); o.location=loc; o.rotation_euler=rot; o.scale=(sc_,)*3; return o
ring=[(.42,-.5),(.98,-.5),(1.05,0),(.98,.5),(.42,.5),(.36,0),(.42,-.5)]
bead=lathe('bead',[(r*.5,z*.36) for r,z in ring],10,shell,(0,0,0))
inst=link('beads',mesh('beads',bv,bf),None,False); bead.parent=inst; inst.instance_type='FACES'; inst.use_instance_faces_scale=True; inst.show_instancer_for_render=False
# ornaments
disc=[(0,.030),(.010,.028),(.013,.010),(.030,.007),(.052,.003),(.055,0),(.052,-.004),(0,-.004)]
for s in(1,-1): lathe('horned',disc,48,shell,(s*.172,H+.01,.135),(.1,s*.35,0))
for s in(1,-1): lathe('ear',[(.008,-.003),(.030,-.003),(.032,0),(.030,.003),(.008,.003),(.008,-.003)],40,shell,(K.x+s*.095,K.y-.01,.045),(0,s*.5,0))
lathe('bangle',[(.040+.007*math.cos(t),.011*math.sin(t)) for t in[i*6.2832/12 for i in range(13)]],56,shell,(.232,H-.545,.052),(1.45,0,0))
for i in range(26):  # I-shaped beads
    x=random.uniform(-.12,.12); y=H-.05-random.random()*.36
    lathe('I',[(0,-.012),(.0046,-.012),(.0046,-.009),(.0026,-.007),(.0026,.007),(.0046,.009),(.0046,.012),(0,.012)],12,shell,(x,y,fz(x,y)+torso(x,y)+.008),(1.57,random.gauss(0,.2),random.random()*3))
# pots, burnishing shell, anvil
pp=[(0,0),(.05,.004),(.095,.035),(.115,.08),(.105,.12),(.070,.150),(.060,.165),(.085,.200),(.092,.204),(.080,.198),(.052,.165),(.060,.15),(.095,.12),(.103,.08),(.08,.035),(0,.012)]
lathe('p1',pp,72,pot,(.34,H-1.22,.03),(.35,.5,0),1.0); lathe('p2',pp,72,pot,(-.36,H-.80,.05),(-1.2,.2,.5),.86); lathe('p3',pp,72,pot,(.33,H-1.62,.02),(.1,-.2,0),1.12); lathe('p4',pp,72,clay,(-.30,H-1.75,.04),(1.1,.3,1),.95)
AN=Vector((-.215,H-1.40,.02))
lathe('anvil',[(0,.075),(.017,.074),(.020,.060),(.018,.036),(.024,.024),(.046,.018),(.052,.008),(.046,-.004),(0,-.012)],48,clay,AN,(.55,-.45,0),1.15)
lathe('dish',[(0,0),(.03,.004),(.052,.018),(.058,.030),(.054,.030),(.03,.010),(0,.006)],48,shell,(-.31,H-1.30,.02),(.15,.1,0))
for d in((-.012,.004),(.016,-.008)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.016,segments=24,ring_count=16,location=(-.31+d[0],H-1.30+d[1],.045)); o=bpy.context.object; o.scale=(1.2,.85,.6); o.data.materials.append(shell); bpy.ops.object.shade_smooth()
for i in range(420):  # crumbs
    x,y=random.uniform(-W,W),random.uniform(-L,L)
    if abs(x)<.2 and y>H-.6: continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=random.uniform(.003,.013),location=(x,y,fz(x,y)+.003)); o=bpy.context.object; o.scale=(1,random.uniform(.6,1),.6); o.data.materials.append(soil if random.random()<.7 else clay)
# light and camera
def light(kind,loc,to,en,c,size,**k):
    d=bpy.data.lights.new('l',kind); d.energy=en; d.color=c
    if kind=='SPOT': d.spot_size=k['ang']; d.spot_blend=.85; d.shadow_soft_size=size
    else: d.size=size
    o=bpy.data.objects.new('l',d); col.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('SPOT',(-1.15,1.75,2.5),(0,H-.28,0),330,(1,.82,.60),.10,ang=.62)
light('SPOT',(.9,-1.5,2.6),(-.05,H-1.25,0),60,(1,.72,.48),.2,ang=.62)
light('AREA',(0,-2.6,2.6),(0,0,0),9,(.45,.62,1),2.)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.01,.014,.025,1); bg.inputs[1].default_value=.6
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); col.objects.link(co); sc.camera=co
co.location=(.10,-1.25,2.45); tgt=Vector((0,.36,.05)); co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler(); cam.lens=50; cam.sensor_fit='VERTICAL'; cam.sensor_height=36
cam.dof.use_dof=True; cam.dof.focus_distance=(Vector((0,H-.1,.1))-co.location).length; cam.dof.aperture_fstop=5.6
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=spp; cy.use_adaptive_sampling=True; cy.use_denoising=True; cy.max_bounces=4
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1080,1920,pct
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.45
sc.render.filepath=out; t=time.time(); bpy.ops.render.render(write_still=True); print('BEADS',nb,'RENDER_S',round(time.time()-t,1))
