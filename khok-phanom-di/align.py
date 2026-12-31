"""Matches a finished narration recording to the script and writes timing.json plus a trimmed 48 kHz voice.wav.
usage: align.py narration.mp3 voice.wav
Phrase boundaries are placed where pauses in the recording best fit the expected length of each phrase."""
import json,subprocess,sys,wave
import numpy as np
from timeline import phrases,HERE,SHOTS
SR=48000; HOP=.02
def load(p): return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',p,'-ac','1','-ar',str(SR),'-f','s16le','-']),np.int16).astype(np.float32)/32768
def loud(a):
    n=int(HOP*SR); m=len(a)//n; e=np.sqrt((a[:m*n].reshape(m,n)**2).mean(1)); return e/np.percentile(e,95)
def boundaries(e,exp,last,A=10.,R=3.,Z=1.5):
    """dynamic programme over frame positions; last[j] is True where phrase j ends a paragraph"""
    q=e<.055; run=np.zeros(len(e)); i=0
    while i<len(e):
        if q[i]:
            j=i
            while j<len(e) and q[j]: j+=1
            run[i:j]=(j-i)*HOP; i=j
        else: i+=1
    mid=np.minimum(np.cumsum(q)-np.maximum.accumulate(np.where(~q,np.cumsum(q),0)),(np.cumsum(q[::-1])-np.maximum.accumulate(np.where(~q[::-1],np.cumsum(q[::-1]),0)))[::-1])*HOP
    F=len(e); INF=1e9; cost=np.full(F+1,INF); cost[0]=0; back=[]; cv=np.append(0,np.cumsum(~q))*HOP; k=cv[-1]/sum(exp)   # compare voiced time only
    for j,x in enumerate(exp):
        x*=k; lo,hi=max(1,int(.35*x/HOP)),int(2.4*x/HOP)+50; best=np.full(F+1,INF); arg=np.zeros(F+1,int)
        for d in range(lo,hi):
            c=cost[:F+1-d]+A*np.log(np.maximum(cv[d:]-cv[:F+1-d],.02)/x)**2; t=best[d:]; b=c<t; t[b]=c[b]; arg[d:][b]=(np.arange(F+1-d))[b]
        if j<len(exp)-1:
            w=np.append(run,0); m=np.append(mid,0); best+=np.where(w>0,-R*np.minimum(w,.35 if not last[j] else .9)/.35-.3*np.minimum(m,.2)/.2,Z+(3 if last[j] else 0))
        cost=best; back.append(arg)
    b=[F]
    for arg in back[::-1]: b.append(int(arg[b[-1]]))
    return b[::-1]
def syl(w):
    """syllables, the steadiest predictor of spoken length in Thai"""
    import re
    from pythainlp.tokenize import syllable_tokenize
    t=re.sub('[.?,]','',w).replace('เล่นๆ','เล่นเล่น'); return max(1,len([x for x in syllable_tokenize(t) if x.strip()]))
def align(a):
    on=np.where(np.abs(a)>.015*max(.2,np.abs(a).max()))[0]; a=a[max(0,on[0]-int(.04*SR)):on[-1]+int(.12*SR)]; e=loud(a); P=[(n,w,i==len(ws)-1) for n,ws in phrases() for i,w in enumerate(ws)]
    B=boundaries(e,[syl(w)*.205+.05 for _,w,l in P],[l for *_,l in P]); out=[]
    for (n,w,_),s,t in zip(P,B,B[1:]): v=np.where(e[s:t]>.055)[0]; s2,t2=(s+v[0],s+v[-1]+1) if len(v) else (s,t); out.append((n,w,s2*HOP,t2*HOP))
    return a,out
if __name__=='__main__':
    a,ph=align(load(sys.argv[1])); t=0; sc=[]; parts=[]
    for n in SHOTS:
        L=[p for p in ph if p[0]==n]; a0,a1=max(0,L[0][2]-.05),min(len(a)/SR,L[-1][3]+.12); seg=a[int(a0*SR):int(a1*SR)].copy(); f=int(.012*SR); seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f)
        lead=.35 if n<8 else .9; tail={7:.8,8:1.8}.get(n,.45); d=lead+len(seg)/SR+tail; nat=sum(x for _,x in SHOTS[n])
        sc.append(dict(scene=n,start=round(t,3),end=round(t+d,3),stretch=round(d/nat,2),phrases=[dict(text=w,start=round(t+lead+s-a0,3),end=round(t+lead+x-a0,3)) for _,w,s,x in L])); parts+=[np.zeros(int(lead*SR)),seg,np.zeros(int(tail*SR))]; t+=d
    json.dump(dict(estimated=False,total=round(t,3),scenes=sc),open(f'{HERE}/timing.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    v=np.concatenate(parts); v=v/np.abs(v).max()*.89; o=wave.open(sys.argv[2],'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((v*32767).astype(np.int16).tobytes()); print('total',round(t,2)); [print(x['scene'],round(x['end']-x['start'],2),'stretch',x['stretch']) for x in sc]
