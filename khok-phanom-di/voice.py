"""Creates the narration with an ElevenLabs voice and writes real timings.
usage: voice.py VOICE_ID out.wav      (the API key is added to requests outside this script)
Each paragraph is cached, so changing one line only regenerates that line."""
import base64,hashlib,json,os,subprocess,sys,urllib.request,urllib.error,wave
import numpy as np
from timeline import phrases,HERE,SHOTS
VID,OUTWAV=sys.argv[1:3]; SR=48000; MODEL=os.environ.get('KPD_TTS_MODEL','eleven_v3'); C=os.environ.get('KPD_OUT','/tmp/claude-0/s/656857961296/scratchpad/work')+'/voice'; os.makedirs(C,exist_ok=True)
SET=dict(stability=.5,similarity_boost=.85,style=0.,use_speaker_boost=True)
def tts(text):
    body=dict(text=text,model_id=MODEL,voice_settings=SET); key=hashlib.sha1((VID+json.dumps(body,sort_keys=True)).encode()).hexdigest()[:16]; f=f'{C}/{key}.json'
    if not os.path.exists(f):
        rq=urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VID}/with-timestamps?output_format=mp3_44100_128',json.dumps(body).encode(),{'Content-Type':'application/json','User-Agent':'clip-builder'})
        try: d=urllib.request.urlopen(rq,timeout=180).read()
        except urllib.error.HTTPError as e: raise SystemExit(f'ElevenLabs {e.code}: {e.read().decode()[:400]}')
        open(f,'wb').write(d)
    j=json.load(open(f)); m=f[:-5]+'.mp3'; open(m,'wb').write(base64.b64decode(j['audio_base64'])); pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i',m,'-ac','1','-ar',str(SR),'-f','s16le','-']); return np.frombuffer(pcm,np.int16).astype(np.float32)/32768,j['alignment']
if __name__=='__main__':
    t=0; sc=[]; parts=[]
    for n,ws in phrases():
        text=' '.join(ws); a,al=tts(text); ch=al['characters']; s,e=al['character_start_times_seconds'],al['character_end_times_seconds']; assert ''.join(ch)==text,'alignment text differs from the script'
        on=np.where(np.abs(a)>.012)[0]; a0,a1=max(0,on[0]/SR-.03),min(len(a)/SR,on[-1]/SR+.12); a=a[int(a0*SR):int(a1*SR)]
        lead=.35 if n<8 else .9; tail={7:.8,8:1.8}.get(n,.45); ph=[]; i=0
        for w in ws: ph.append(dict(text=w,start=round(t+lead+max(0,s[i]-a0),3),end=round(t+lead+min(a1,e[i+len(w)-1])-a0,3))); i+=len(w)+1
        d=lead+len(a)/SR+tail; nat=sum(x for _,x in SHOTS[n]); sc.append(dict(scene=n,start=round(t,3),end=round(t+d,3),stretch=round(d/nat,2),phrases=ph)); parts+=[np.zeros(int(lead*SR)),a,np.zeros(int(tail*SR))]; t+=d
    json.dump(dict(estimated=False,total=round(t,3),scenes=sc),open(f'{HERE}/timing.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    v=np.concatenate(parts); v=v/np.abs(v).max()*.89; o=wave.open(OUTWAV,'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((v*32767).astype(np.int16).tobytes())
    print('total',round(t,2)); [print(x['scene'],round(x['end']-x['start'],2),'stretch',x['stretch']) for x in sc]
