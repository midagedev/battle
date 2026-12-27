# cutsong.py SONG OUT SECOND [TEMPO]: the song cut for the film, 48 s. It falls at 8.000 s, ends at 28 s and is gone by 33.6 s, as if that were all; at 38.000 s it falls again.
# SECOND is where in the song the second fall is, in seconds after the first.
import subprocess,sys
import numpy as np
R=48000;f,out=sys.argv[1:3];SECOND=float(sys.argv[3]);LONG=48
def song(tempo):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',f'atempo={tempo:.6f}','-ac','2','-ar',str(R),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2)
x=song(1) if len(sys.argv)<5 else song(120/float(sys.argv[4])) # its tempo, when that isn't 120
m=x.mean(1)
def band(v,a,b):
    F=np.fft.rfft(v);q=np.fft.rfftfreq(len(v),1/R);F[(q<a)|(q>b)]=0;return np.fft.irfft(F,len(v))
def env(v,w):return np.sqrt(np.convolve(v*v,np.ones(w)/w,'same'))
low=env(band(m,30,150),480)
full=np.median(low[int(17*R):int(22*R)]);seg=low[int(14.5*R):int(17*R)]
fall=14.5+np.argmax(seg>full*.6)/R
# The attack itself: the steepest rise of everything within 60 ms of that.
e=env(m,96);a=int((fall-.06)*R);d=np.diff(e[a:a+int(.12*R)][::24]);fall2=(a+np.argmax(d)*24)/R
def beats(a,b):
    H=256;v=m[int(a*R):int(b*R)];n=(len(v)-1024)//H;S=np.log1p(40*np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(v,1024)[::H][:n]*np.hanning(1024))));on=np.maximum(np.diff(S,axis=0),0).sum(1);on=np.maximum(on-np.convolve(on,np.ones(170)/170,'same'),0);t=np.arange(len(on))*H/R
    q=np.arange(116,124,.02);p=[abs((on*np.exp(-2j*np.pi*t*k/60)).sum())+abs((on*np.exp(-2j*np.pi*t*k/30)).sum()) for k in q];return q[int(np.argmax(p))]
bpm=beats(fall2,min(fall2+15,len(m)/R));k=bpm/120
take=lambda a,b:x[max(0,round(a*R)):max(0,round(a*R))+round((b-a)*R)].copy()
def soft(v,a,z):
    v=v.copy();n=int(a*R);v[:n]*=np.linspace(0,1,n)[:,None];n=int(z*R)
    if n:v[-n:]*=(np.cos(np.linspace(0,np.pi/2,n))**2)[:,None]
    return v
y=np.zeros((int(LONG*R),2),np.float32)
def put(v,at):p=round(at*R);v=v[:len(y)-p];y[p:p+len(v)]+=v
rms=lambda v:np.sqrt((v**2).mean())+1e-9
# To the fall at 8 s, and on to 28 s.
lead=take(max(0,fall2-8),fall2);put(soft(lead,.02,.002),8-len(lead)/R);body=take(fall2,fall2+20);put(soft(body,0,.004),8)
# The end that is meant to be believed: one last blow on 28 s that rings away over the song's own lonely beginning, slower and softer until there is nothing at 33.6 s.
blow=take(fall2,fall2+.5);ring=np.zeros((int(5.6*R),2),np.float32)
for n,g in enumerate([.95,.5,.33,.22,.15,.10,.07,.045,.03,.02]):
    p=int(n*.5*R);q=blow*g*np.exp(-np.arange(len(blow))/R*(2.2 if n else 1))[:,None];q=soft(q,.03 if n else 0,.08);ring[p:p+len(q)]+=q
end=soft(take(0,5.6),.05,3.2);put(ring+end*min(rms(body)*.42/rms(take(0,5.6)),4),28)
# Quiet. One note as the row is lit (36 s), the song's own last breath before its fall, and then the second fall at 38 s.
note=soft(take(0,1.4),.004,1.3);put(note*min(rms(body)*.5/rms(note),4),36)
rise=soft(take(fall2-1.5,fall2),1.2,.002);put(rise*.8,36.5)
again=take(fall2+SECOND,fall2+SECOND+8);put(soft(again,0,.004),38);put(soft(ring[:2*R],0,1.2)*1.2,46)
y*=.89/np.abs(y).max()
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','-',out],input=y.astype(np.float32).tobytes(),check=True)
l=env(band(y.mean(1),30,150),480)
print(f"{out}: {len(y)/R:.1f} s, falls at 8.000 (song {fall2:.3f}), {bpm:.2f} BPM, song ends {len(m)/R:.1f}")
print('  low per bar of 2 s',' '.join(f"{20*np.log10(l[int(s*R):int((s+2)*R)].mean()+1e-6):.0f}" for s in range(0,int(LONG)-1,2)))
