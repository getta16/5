"""Shot order and estimated timing. When the voice file arrives, write timing.json with real scene and phrase times and rebuild."""
import json,os,re
HERE=os.path.dirname(os.path.abspath(__file__))
# scene -> [(shot, native seconds)]
SHOTS={1:[('s1',7.6)],2:[('s2a1',9.4),('s2b',6.6),('s2c1',4.8)],3:[('s3a',6.2),('s3b',6.4)],4:[('s4a',7.4),('s4b',6.0)],5:[('s5a',8.6),('s5b',4.6)],6:[('s6',11.2)],7:[('s7',11.4)],8:[('s1end',6.8)]}
SYL={'...':0}
def phrases():
    out=[]
    for i,p in enumerate(q for q in open(f'{HERE}/narration.txt',encoding='utf-8').read().split('\n') if q.strip()):
        out.append((i+1,[w for w in p.split(' ') if w]))
    return out
def weight(w): # spoken length is roughly the number of base characters, with a hold after "..." and "?"
    base=len(re.sub('[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e.?,]','',w)); return base/12.2+.16+(.55 if '...' in w else 0)+(.30 if '?' in w else 0)
def timeline():
    f=f'{HERE}/timing.json'
    if os.path.exists(f): return json.load(open(f,encoding='utf-8'))
    t=0; sc=[]
    for n,ws in phrases():
        d=sum(s for _,s in SHOTS[n]); lead=.35 if n<8 else .9; tail={7:.75,8:1.7}.get(n,.45); tot=sum(map(weight,ws)); k=(d-lead-tail)/tot; q=t+lead; ph=[]
        for w in ws: e=q+weight(w)*k; ph.append(dict(text=w,start=round(q,3),end=round(e-.10*k,3))); q=e
        sc.append(dict(scene=n,start=round(t,3),end=round(t+d,3),pace=round(1/k,2),phrases=ph)); t+=d
    return dict(estimated=True,total=round(t,3),scenes=sc)
if __name__=='__main__':
    T=timeline(); print(T['total'])
    for s in T['scenes']: print(s['scene'],s['start'],s['end'],'pace',s['pace'])
