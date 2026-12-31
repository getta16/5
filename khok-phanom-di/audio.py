"""Original music bed and sound effects, synthesised from scratch. usage: audio.py out.wav [voice.wav]"""
import sys,numpy as np,wave
from timeline import timeline,SHOTS
SR=48000; T=timeline(); N=int((T['total'])*SR); g=np.random.RandomState(7); L=np.zeros((N,2)); FX=np.zeros((N,2))
def add(buf,x,t,gain=1.,pan=0.):
    i=int(t*SR); x=x if x.ndim==2 else np.stack([x*np.sqrt((1-pan)/2),x*np.sqrt((1+pan)/2)],1)*1.0
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if n>0: buf[i:i+n]+=x[:n]*gain
def tt(d): return np.arange(int(d*SR))/SR
def band(x,lo,hi): X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X*=(1/(1+(lo/np.maximum(f,1e-3))**4))*(1/(1+(f/hi)**4)); return np.fft.irfft(X,len(x))
def nz(d,lo,hi): x=band(g.randn(int(d*SR)),lo,hi); return x/(np.abs(x).max()+1e-9)
def env(n,a,r): e=np.ones(n); a=min(n,int(a*SR)); r=min(n,int(r*SR)); e[:a]*=np.linspace(0,1,a)**1.5; e[n-r:]*=np.linspace(1,0,r)**1.5; return e
def rev(x,d=2.6,wet=.3):
    n=int(d*SR); ir=np.stack([band(g.randn(n),150,5200)*np.exp(-np.arange(n)/SR*3.0/d*1.7) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); m=len(x)+n; F=np.fft.rfft(x,m,axis=0)*np.fft.rfft(ir,m,axis=0); return x+wet*np.fft.irfft(F,m,axis=0)[:len(x)]
A=lambda m:440*2**((m-69)/12)
def pluck(m,d=2.4,v=1.):   # wooden bar, like a ranat
    t=tt(d); f=A(m); return v*(np.sin(2*np.pi*f*t)*np.exp(-t*3.4)+.42*np.sin(2*np.pi*f*3.98*t)*np.exp(-t*11)+.16*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*26)+.10*g.randn(len(t))*np.exp(-t*190))
def gong(m,d=6.,v=1.): t=tt(d); f=A(m); return v*sum(a*np.sin(2*np.pi*f*r*t+p)*np.exp(-t*k) for r,a,k,p in((1,1,.55,0),(1.483,.5,.9,1),(2.01,.42,1.1,2),(2.74,.28,1.7,.5),(3.76,.16,2.6,1.4)))*np.minimum(1,t*60)
def drum(v=1.,f=58): t=tt(1.1); return v*(np.sin(2*np.pi*(f*t+26*(1-np.exp(-t*22))/22*1.6))*np.exp(-t*5.2)+.10*nz(1.1,300,2600)*np.exp(-t*55))
def pad(notes,d,v=1.,br=900):
    t=tt(d); x=np.zeros((len(t),2))
    for m in notes:
        for c in(0,1):
            for dt in(-.05,.04,.09): f=A(m+dt*(1 if c else -1)); x[:,c]+=sum(np.sin(2*np.pi*f*h*t+g.rand()*6.28)/h**1.55*(1+.25*np.sin(2*np.pi*(.07+.03*h)*t+h+c)) for h in range(1,6))
    for c in(0,1): x[:,c]=band(x[:,c],40,br)
    return x/len(notes)*env(len(t),1.8,1.8)[:,None]*v*.12
S={s['scene']:s for s in T['scenes']}; shot={}
for n,s in S.items():
    d0=sum(x for _,x in SHOTS[n]); k=(s['end']-s['start'])/d0; t=s['start']
    for nm,d in SHOTS[n]: shot[nm]=(t,d*k); t+=d*k
# music: D minor pentatonic, warm major lift for the living village, bare for the child
for nm,notes,v,br in(('s1',(26,38,45),1.15,500),('s2a1',(38,45,50),.75,800),('s2b',(26,38,44),1.2,520),('s2c1',(26,38,45,53),1.15,700),('s3a',(38,45,53,57,60),1.,1500),('s3b',(41,48,53,57,64),1.05,1900),('s4a',(38,45,50,57),.8,1100),('s4b',(34,46,53,57,62),1.,1300),('s5a',(26,38,45,50),1.,650),('s5b',(38,45,50,53),1.,1100),('s6',(38,45,53),.8,620),('s7',(34,41,50,53,57,60),1.05,1500),('s1end',(26,38,45,53),1.1,700)): t,d=shot[nm]; add(L,pad(notes,d+2.6,v,br),t-.9)
penta=[62,65,67,69,72,74,77]
def mel(nm,seq,step,v,off=.3):
    t,d=shot[nm]; i=0
    while off+i*step<d-.2: m=seq[i%len(seq)]; m and add(L,pluck(m,2.4,v*(.8+.3*g.rand())),t+off+i*step+g.randn()*.008,1.,(g.rand()-.5)*.6); i+=1
mel('s2a1',[62,0,69,0,67,0,65,0],.42,.10); mel('s3a',[62,69,74,72,69,67,65,67],.375,.12); mel('s3b',[65,72,77,74,72,69,72,67],.375,.13); mel('s4a',[62,69,65,72],.25,.075); mel('s4b',[74,0,69,0,72,0,65,0],.5,.09); mel('s5b',[62,0,65,69,0,67,0,0],.40,.11); mel('s7',[74,0,72,0,69,0,65,0,67,0,62,0],.62,.12,.9); mel('s6',[62,0,0,0,65,0,0,0],.8,.06,.5)
for nm,m,v in(('s1',38,.34),('s2b',33,.24),('s2c1',38,.30),('s3a',45,.18),('s5a',38,.20),('s6',33,.26),('s7',41,.17),('s1end',38,.34)): add(L,gong(m,7,v),shot[nm][0]+.03)
for nm in('s1','s2b','s2c1','s5a','s6','s1end'): add(L,drum(.62),shot[nm][0])
t,d=shot['s2b']; [add(L,drum(.30+.05*i,50),t+.9+i*.92) for i in range(int((d-1)/.92))]
t,d=shot['s6']; [ (add(L,drum(.26,46),t+d*.42+i*1.05),add(L,drum(.16,44),t+d*.42+i*1.05+.26)) for i in range(int(d*.5/1.05))]
def riser(t,d,v=.2): x=nz(d,300,5000)*np.linspace(0,1,int(d*SR))**2.6; add(FX,x,t-d,v)
for nm,d in(('s2c1',1.4),('s3a',1.3),('s4b',.9),('s7',1.2),('s1end',1.4)): riser(shot[nm][0],d,.13)
# effects
t,d=shot['s1']; add(FX,nz(d,60,320)*env(int(d*SR),.5,.8),t,.09); [add(FX,np.sin(2*np.pi*(2600+900*g.rand())*tt(.05))*np.exp(-tt(.05)*120),t+.2+i*.055*(1+.02*i),.045,(g.rand()-.5)) for i in range(26)]
t,d=shot['s2a1']; u=d*.40/3
for k in range(3): n=int(u*.72*SR); x=band(g.randn(n),900,7200)*(1+.7*np.interp(np.arange(n),np.arange(0,n,400),g.randn(len(np.arange(0,n,400))))); add(FX,x/np.abs(x).max()*env(n,.06,.16),t+k*u,.20,.15)
add(FX,nz(d,900,3800)*env(int(d*SR),1,1)*(.6+.4*np.sin(tt(d)*1.1)),t,.018)
t,d=shot['s2b']; [add(FX,nz(.35,200,1600)*np.exp(-tt(.35)*(9+8*g.rand())),t+.4+g.rand()*(d-1),.05+.05*g.rand(),g.rand()-.5) for _ in range(17)]
t,d=shot['s2c1']; add(FX,nz(d*.8,1400,8500)*env(int(d*.8*SR),.6,1.6),t+.3,.075)
for nm,v in(('s3a',.055),('s3b',.060),('s7',.050)):
    t,d=shot[nm]; x=np.stack([nz(d+1,180,1500),nz(d+1,180,1500)],1)*(.55+.45*np.sin(tt(d+1)*2*np.pi*.23+1))[:,None]*env(int((d+1)*SR),.7,1.)[:,None]; add(FX,x,t-.3,v*1.6)
    for _ in range(5 if nm!='s7' else 2):
        f0=2300+g.rand()*1500; q=t+.4+g.rand()*(d-1.2); p=g.rand()*1.4-.7; [add(FX,(lambda z:np.sin(2*np.pi*(f0*z+260*np.sin(z*46)/46*3))*np.sin(np.pi*z/.11)**2)(tt(.11)),q+j*.17,.022,p) for j in range(g.randint(2,5))]
    if nm=='s7': c=np.zeros(int(d*SR)); z=tt(d); c+=np.sin(2*np.pi*4100*z)*(np.sin(2*np.pi*17*z)>.2)*(.5+.5*np.sin(2*np.pi*.7*z)); add(FX,c*env(len(c),1.5,1.5),t,.0055,.4)
t,d=shot['s4a']; k=d/7.4; dr=[];q=.10
for i in range(26): dr.append(q); q+=max(.085,.46*.86**i)
def click(v,f=2100,p=0.): z=tt(.09); add(FX,(np.sin(2*np.pi*f*z)+.5*np.sin(2*np.pi*f*2.71*z))*np.exp(-z*95)+.25*g.randn(len(z))*np.exp(-z*420),CL[0],v,p)
for i,x in enumerate(dr): CL=[t+x*k]; click(.15*(1-.012*i),1900+g.rand()*500)
for _ in range(430): x=2.9+3.6*g.rand()**.75; CL=[t+x*k]; click(.022+.028*g.rand(),1700+1900*g.rand(),g.rand()*1.6-.8)
t,d=shot['s4b']; add(FX,np.stack([nz(d,40,420),nz(d,40,420)],1)*env(int(d*SR),.4,.7)[:,None],t,.17)
for _ in range(16): z=tt(.16); f0=300+500*g.rand(); add(FX,np.sin(2*np.pi*(f0*z+f0*2.2*z*z))*np.sin(np.pi*z/.16)**2,t+.2+g.rand()*(d-.6),.035,g.rand()*1.4-.7)
t,d=shot['s5b']; add(FX,nz(d,90,900)*env(int(d*SR),.5,.8),t,.05); [add(FX,nz(.03,900,9000)*np.exp(-tt(.03)*160),t+g.rand()*d,.03+.12*g.rand()**3,g.rand()-.5) for _ in range(80)]
t,d=shot['s6']; add(FX,nz(d,60,380)*env(int(d*SR),1,1.5),t,.06)
mx=rev(L,3.0,.34)+rev(FX,1.5,.14); fade=np.ones(N); n=int(2.2*SR); fade[-n:]=np.linspace(1,0,n)**1.4; mx*=fade[:,None]
if len(sys.argv)>2:
    w=wave.open(sys.argv[2]); v=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768; v=v.reshape(-1,w.getnchannels()).mean(1); assert w.getframerate()==SR,'voice must be 48 kHz'
    v=np.pad(v,(0,max(0,N-len(v))))[:N]; e=np.sqrt(np.convolve(v**2,np.ones(4800)/4800,'same')); e=np.convolve(np.minimum(1,e/.05),np.hanning(9600)/np.hanning(9600).sum(),'same'); on=e>.6; mrms=np.sqrt((mx[on]**2).mean()); vr=np.sqrt((v[on]**2).mean()); mg=min(1.6,vr/10**(9/20)/mrms); mx=mx*mg   # music bed sits 9 dB under the voice before ducking
    mx=mx*(1-.55*e)[:,None]; print('voice over music while speaking: %.1f dB'%(20*np.log10(vr/np.sqrt((mx[on]**2).mean())))); mx=mx+v[:,None]
mx=np.tanh(mx/np.abs(mx).max()*1.25)*.86; o=wave.open(sys.argv[1],'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mx*32767).astype(np.int16).tobytes()); print('audio',round(N/SR,2),'s')
