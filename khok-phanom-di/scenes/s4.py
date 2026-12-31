"""4b: shells on a reef far away. Also renders the bead sprites for 4a."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nature import *
if sys.argv[1]=='sprites':
    reset(4); random.seed(4); setup(48,.12); sc=bpy.context.scene; sc.render.film_transparent=True; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.resolution_x,sc.render.resolution_y=360,200
    light('AREA',(-2,-2.2,2.6),(0,0,0),120,(1,.90,.76),1.); light('AREA',(2.4,-1.5,.6),(0,0,0),22,(.65,.78,1),1.); world([(0,(.30,.30,.32))],.5); prof=[(.30,-.13),(.44,-.145),(.495,-.10),(.50,0),(.49,.10),(.44,.145),(.30,.13),(.13,.115),(.11,0),(.13,-.115),(.30,-.13)]
    setcam((V((0,-6,1.5)),V((0,0,0)),36*6.18/2/1.0*.5*2)); bpy.context.scene.camera.data.type='ORTHO'; bpy.context.scene.camera.data.ortho_scale=1.16; bpy.context.scene.camera.data.sensor_fit='HORIZONTAL'
    for i in range(7):
        m=mat('sh%d'%i,(.74+random.uniform(-.1,.05),.62+random.uniform(-.1,.05),.47+random.uniform(-.1,.06)),(.97,.92,.83),5+i,.30,.12,26,dist=.01); o=lathe('b',[(r*(1+.03*random.random()),z) for r,z in prof],72,m,(0,0,0),(random.gauss(0,.05),random.gauss(0,.045),random.random()*6),1,.05); sc.render.filepath=f'{OUT}/bead{i}.png'; so=os.dup(1); os.dup2(os.open(os.devnull,1),1); bpy.ops.render.render(write_still=True); os.dup2(so,1); bpy.data.objects.remove(o)
    sys.exit()
reset(44)
g=lambda x,y:.10*N(x,y,0,s=.45)+.022*math.sin(y*15+2.4*N(x,y,3,s=.8))+.006*N(x,y,2,s=9)
surf('sand',520,520,lambda u,v:((u*2-1)*7,-3+v*14,g((u*2-1)*7,-3+v*14)),mat('sand',(.36,.29,.19),(.56,.48,.34),5,.95,.5,90,dist=.008))
cols=[((.42,.13,.10),(.72,.30,.22)),((.50,.30,.10),(.80,.56,.24)),((.26,.13,.32),(.50,.30,.55)),((.36,.36,.20),(.62,.60,.36)),((.60,.46,.36),(.84,.70,.56))]
cm=[mat('c%d'%i,a,b,9,.8,.7,60) for i,(a,b) in enumerate(cols)]
def branch(p,d,L_,r,m,dep):
    q=p+d*L_; tube([p,p.lerp(q,.5)+V((random.gauss(0,.01),)*3),q],r,r*.72,m,3); 
    if dep==0: ball(q,r*.80,m); return
    for _ in range(random.choice((2,3))): branch(q,(d+V((random.gauss(0,.48),random.gauss(0,.48),random.gauss(.20,.22)))).normalized(),L_*random.uniform(.66,.88),r*.74,m,dep-1)
def coral(x,y,s_,m): 
    for _ in range(4): branch(V((x+random.gauss(0,.05)*s_,y+random.gauss(0,.05)*s_,g(x,y)-.03)),V((random.gauss(0,.5),random.gauss(0,.5),1)).normalized(),.17*s_,.034*s_,m,4)
for x,y,s_,m in((-.95,1.2,1.1,0),(1.05,1.5,1.25,2),(-1.7,2.6,1.7,1),(1.9,3.0,1.8,0),(.1,3.9,1.7,3),(-3.0,4.6,2.3,2),(3.4,5.2,2.4,1),(-.9,5.8,2.3,0)): coral(x,y,s_,cm[m])
for x,y,r,m in((-1.45,1.05,.34,3),(1.65,1.0,.30,4),(.75,2.7,.42,1),(-2.6,3.4,.62,4),(2.9,3.9,.70,3),(-.2,7,1.1,2)):
    surf('br',110,60,lambda u,v:((lambda a,b,rr:(x+rr*math.cos(a)*math.sin(b),y+rr*math.sin(a)*math.sin(b),g(x,y)-.05+rr*.78*math.cos(b)))(u*6.2832,v*1.75,r*(1+.10*N(math.cos(u*6.28)*2,math.sin(u*6.28)*2,v*3+x,s=.6)+.028*abs(math.sin(9*N(math.cos(u*6.28)*2,math.sin(u*6.28)*2,v*4,s=.9)))))),cm[m])
def cone(x,y,s_,rz,m):  # cone shell
    n=70; seg=64; v=[]
    for j in range(n+1):
        t=j/n; r=(.36*(t/.80)**.92 if t<.80 else .36*(1-((t-.80)/.20)**1.15*.96)); st=0 if t<.80 else .018*math.sin((t-.80)/.20*22)
        for i in range(seg): a=2*math.pi*i/seg; sp=.045*(i/seg-.5) if t>.78 else 0; v.append(((r+st)*math.cos(a),(r+st)*math.sin(a),t-.5+sp*.6))
    o=link('cone',mesh('cone',v,[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(n) for i in range(seg)]),m); o.scale=(s_,)*3; o.location=(x,y,g(x,y)+.30*s_); o.rotation_euler=(1.50,.12,rz)
def clam(x,y,s_,rz,rx,m):
    f=lambda u,v:(lambda a,r:(r*math.sin(a)*1.12*(1+.05*math.sin(a*26)*r),r*math.cos(a)*.98*(1+.05*math.sin(a*26)*r),.42*math.sin(min(1,r)*math.pi*.52)*(1-.30*r)*(1+.045*math.cos(a*26)*r)))((u*2-1)*1.38,v); o=surf('clam',210,60,f,m); d=o.modifiers.new('s','SOLIDIFY'); d.thickness=.05; o.scale=(s_,)*3; o.location=(x,y,g(x,y)+.02); o.rotation_euler=(rx,0,rz)
s1=mat('conus',(.36,.17,.075),(.95,.88,.75),4.5,.22,.05,60); s2=mat('clamM',(.78,.66,.52),(.96,.91,.82),3,.42,.25,50)
cone(.10,.52,.42,.75,s1); cone(-.36,.98,.30,2.3,s1); cone(.62,1.15,.26,-.6,s1); clam(-.42,.40,.24,.5,.10,s2); clam(.50,.62,.17,-.8,.05,s2); clam(.12,1.42,.30,2.7,.15,s2)
for _ in range(420): x,y=random.uniform(-3,3),random.uniform(-.8,6); r=random.uniform(.006,.030); ball((x,y,g(x,y)+r*.2),r,random.choice((M('shell'),s2,cm[4],cm[1])),(1.2,.8,.45),True)
light('SUN',(-1.2,-.6,4),(0,0,0),2.3,(.86,1,.96),.03); light('AREA',(1,-2.5,3),(0,1,0),50,(.6,.9,1),3.); world([(-1,(.05,.18,.22)),(.0,(.10,.42,.55)),(.35,(.20,.62,.75)),(1,(.55,.95,1.))],.40); setup(exposure=-.55)
def cam(t): e=.35*t+.65*ease(t); return V((-.62+.62*e,-1.75+.95*e,1.05-.42*e)),V((.04,1.0-.38*e,.30-.18*e)),40
s=Shot('s4b',cam,6.0,5,16)
def caust(P,sec):
    x,y=P[:,:,0]*2.3,P[:,:,1]*2.3; a=np.zeros((H,W),np.float32)
    for k,(u,v,w,o) in enumerate(((1,.3,1.1,0),(-.6,1,.9,2),(.2,-1.1,1.3,4),(-1,-.5,1.,1))): a+=np.abs(np.sin((x*u+y*v)*1.7+w*sec+o+1.3*np.sin(x*v*1.9-y*u*1.4+sec*.8+k)))
    return np.clip(1.55-a/1.7,0,1.2)**3
def fx(im,P,C,sky,t,sec,s):
    z=np.linalg.norm(P-C[1].astype(np.float32),axis=-1); c=caust(P,sec)*(~sky)*np.exp(-z/6); im=im*(1+.95*c[:,:,None]*np.array([.85,1.,.95],np.float32)); h=(1-np.exp(-np.minimum(z,60)/6.2))[:,:,None]; yy=np.linspace(0,1,H,dtype=np.float32)[:,None,None]; im=im*(1-h)+np.array([.60,.45,.06],np.float32)*(1.12-.72*yy)*h
    a=np.linspace(-1,1,W,dtype=np.float32)[None,:]+(np.linspace(0,1,H,dtype=np.float32)[:,None])*.55; ray=(np.sin(a*9+sec*.35)*np.sin(a*17-sec*.5+1)+.35*np.sin(a*41+sec*.7)); ray=np.clip(ray,0,1)*(1-yy[:,:,0])**1.4*.22; im=im+ray[:,:,None]*np.array([.95,1.,.70],np.float32)
    return vignette(bloom(DU(im,P,C,s,sec),.8,.45),.38)
DU=Dust(150,((-1.5,-1.2,.1),(1.5,3,1.8)),size=.0035,col=(1.,1.,.8),gain=.45,drift=(.03,.0,.06),seed=6)
main(s,fx)
