"""python voice.py <speaker> : speaks every line of script.json, then Whisper listens and gives the time of each word."""
import json,re,sys,time,difflib,numpy as np,soundfile as sf,mlx.core as mx,mlx_whisper
from mlx_audio.tts.utils import load_model
speaker=sys.argv[1]; only=set(sys.argv[2:]); STYLE='Calm, warm and friendly narrator of a product tutorial. Relaxed, even pace, clear pronunciation.'
m=load_model('mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16')
say_as=json.load(open('say-as.json')) if __import__('os').path.exists('say-as.json') else {}
norm=lambda s:re.findall(r"[a-z0-9']+",s.lower())
def speak(text,seed):
    mx.random.seed(seed); spoken=text
    for a,b in say_as.items(): spoken=spoken.replace(a,b)
    r=list(m.generate_custom_voice(text=spoken,speaker=speaker,language='English',instruct=STYLE,temperature=.6))
    a=np.concatenate([np.array(x.audio) for x in r]); sr=r[0].sample_rate
    nz=np.where(np.abs(a)>0.012)[0]; return a[max(0,nz[0]-int(.05*sr)):nz[-1]+int(.15*sr)],sr
def listen(a,sr):
    import numpy as np
    x=np.interp(np.arange(0,len(a)/sr,1/16000),np.arange(len(a))/sr,a).astype(np.float32)
    r=mlx_whisper.transcribe(x,path_or_hf_repo='mlx-community/whisper-large-v3-turbo',word_timestamps=True,language='en',condition_on_previous_text=False)
    return r['text'].strip(),[w for s in r['segments'] for w in s['words']]
def level(a): return np.clip(a/np.sqrt(np.mean(a[np.abs(a)>.01]**2))*.09,-.98,.98)
def quietest(a,sr,t0,t1):
    """The quietest moment between two words, to cut there."""
    n=int(.02*sr); i0,i1=int(t0*sr),max(int(t1*sr),int(t0*sr)+2*n); e=[np.abs(a[j:j+n]).mean() for j in range(i0,i1,n)]; return i0+int(np.argmin(e))*n
__import__('os').makedirs('tts',exist_ok=True)
out=[]
for s in json.load(open('script.json')):
    if only and s['id'] not in only: continue
    text=' '.join(s['lines']); tries=[]
    for seed in range(1,7):
        a,sr=speak(text,seed); heard,words=listen(a,sr); score=difflib.SequenceMatcher(None,norm(text),norm(heard)).ratio(); rate=len(text)/(len(a)/sr)
        tries.append((round(score,2),-abs(rate-14.5),seed,a,sr,heard,words,rate))
        if score>.985 and 13<rate<16.5: break
    score,_,seed,a,sr,heard,words,rate=max(tries,key=lambda x:x[:2]); a=level(a); k=0
    for i,l in enumerate(s['lines']):
        n=len(l.split()); mine=words[k:k+n] if i<len(s['lines'])-1 else words[k:]
        start=0 if i==0 else cut; cut=len(a) if i==len(s['lines'])-1 else quietest(a,sr,mine[-1]['end']-.05,words[k+n]['start']+.05)
        part=a[start:cut]; nz=np.where(np.abs(part)>.012)[0]; lo,hi=max(0,nz[0]-int(.05*sr)),min(len(part),nz[-1]+int(.12*sr)); part=part[lo:hi].copy(); f=int(.012*sr); part[:f]*=np.linspace(0,1,f); part[-f:]*=np.linspace(1,0,f); off=(start+lo)/sr
        name=f"tts/{s['id']}-{i}.wav"; sf.write(name,part,sr)
        out.append(dict(scene=s['id'],i=i,text=l,file=name,dur=len(part)/sr,words=[dict(w=w['word'].strip(),start=max(0,float(w['start'])-off),end=float(w['end'])-off) for w in mine])); k+=n
        print('  ',s['id'],i,round(len(part)/sr,2),'|',' '.join(w['word'].strip() for w in mine))
    print(f"{s['id']} {rate:.1f} ch/s match {score} seed {seed} tries {len(tries)}",flush=True)
json.dump(out,open('voice.json','w'),indent=1); print('total',round(sum(o['dur'] for o in out),1))
