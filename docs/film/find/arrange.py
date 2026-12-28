# arrange.py SONG OUT [BPM]: bars of one song (room-3 of music.sh), put where the film wants them: 48 s at 120 beats a minute. From 22 s to its end the film has the song as it is:
# its own break, its fall (24 s), its long way, and its end, which begins where the week stops (38 s). Before that its first fall is at 10 s, where the row calls.
import subprocess,sys
import numpy as np
R=48000;LONG=48;f,out=sys.argv[1:3];BPM=float(sys.argv[3]) if len(sys.argv)>3 else 119.80
#        film  to   song
PARTS=[(0,14,6),(14,20,0),(20,22,28),(22,48,30)]
FALLS=(16,32)
# The other song, reel-2, falls four seconds later, and has its end at 46 s.
if 'reel-2' in f:PARTS=[(0,14,10),(14,20,4),(20,22,32),(22,38,34),(38,48,46)];FALLS=(20,36)
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af',f'atempo={120/BPM:.6f}','-ac','2','-ar',str(R),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2)
def band(v,a,b):F=np.fft.rfft(v);q=np.fft.rfftfreq(len(v),1/R);F[(q<a)|(q>b)]=0;return np.fft.irfft(F,len(v))
def fall(near):
    m=x.mean(1);l=np.sqrt(np.convolve(band(m,30,150)**2,np.ones(480)/480,'same'))+1e-4;t=np.arange(int((near-.6)*R),int((near+.6)*R),48);a=t[int(np.argmax([np.log(l[i:i+2400].mean()/l[i-2400:i].mean()) for i in t]))]
    e=np.sqrt(np.convolve(m*m,np.ones(96)/96,'same'))[a-4800:a+4800:24];return(a-4800+int(np.argmax(np.diff(e)))*24)/R
A,B=map(fall,FALLS);print(f'it falls at {A:.3f} and {B:.3f}: {60*32/(B-A):.3f} beats a minute')
first,late=A-FALLS[0],B-FALLS[1]
y=np.zeros((LONG*R,2),np.float32);n=int(.012*R)
for a,z,s in PARTS:
    off=late if s>=FALLS[1]-4 else first;i=round((s+off)*R);k=round((z-a)*R);v=np.zeros((k+n,2),np.float32);w=x[max(0,i):i+k+n];v[max(0,-i):max(0,-i)+len(w)]=w
    if a>0:v[:n]*=np.linspace(0,1,n)[:,None]
    if z<LONG:v[-n:]*=np.linspace(1,0,n)[:,None]
    q=round(a*R);v=v[:LONG*R-q];y[q:q+len(v)]+=v
g=np.interp(np.arange(LONG*R)/R,[0,.02,46.4,47.9,48],[0,1,1,0,0]);y*=g[:,None];y*=.89/np.abs(y).max()
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','-',out],input=y.tobytes(),check=True)
r=lambda a,z:20*np.log10(np.sqrt((y[int(a*R):int(z*R)]**2).mean())+1e-6)
print('each second',' '.join(f'{r(s,s+1):.0f}' for s in range(LONG)))
