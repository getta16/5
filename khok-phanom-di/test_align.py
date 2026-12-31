"""Synthetic check: noise bursts stand in for speech, with uneven pace and some phrases run together."""
import numpy as np
from align import align,SR
from timeline import phrases,weight
for seed in range(4):
    g=np.random.RandomState(seed); a=[np.zeros(int(.4*SR))]; t=.4; truth=[]
    for n,ws in phrases():
        for i,w in enumerate(ws):
            d=(weight(w)-.12)*g.uniform(.78,1.25); m=int(d*SR); x=g.randn(m)*.2*(.55+.45*np.abs(np.sin(np.arange(m)/SR*13))); a.append(x.astype(np.float32)); truth.append((t,t+d)); t+=d
            p=g.uniform(.6,1.1) if i==len(ws)-1 else (0 if g.rand()<.15 else g.uniform(.08,.35)); a.append(np.zeros(int(p*SR))); t+=p
    _,out=align(np.concatenate(a).astype(np.float32)); off=truth[0][0]-out[0][2]; er=np.array([abs(o[2]+off-s) for o,(s,_) in zip(out,truth)]); print('seed',seed,'phrases',len(out),'median %.3f s, over 0.3 s: %d%%, max %.2f s'%(np.median(er),100*(er>.3).mean(),er.max())); assert np.median(er)<.06 and (er>.3).mean()<.25
print('ok')
