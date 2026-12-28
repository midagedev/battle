# beats.py FLAC...: the tempo of each song, where its first beat is, and where it falls: how loud each bar of 2 s is, low and whole.
import subprocess,sys
import numpy as np
R=22050
for f in sys.argv[1:]:
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True).stdout,np.float32)
    H=256;n=(len(x)-1024)//H;S=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,1024)[::H][:n]*np.hanning(1024)))
    L=np.log1p(40*S);on=np.maximum(np.diff(L,axis=0),0).sum(1);on-=np.convolve(on,np.ones(87)/87,'same');on=np.maximum(on,0);t=(np.arange(len(on))+1)*H/R+512/R
    best=max(((abs((on*np.exp(-2j*np.pi*t*b/60)).sum()),b) for b in np.arange(100,140,.05)))
    b=best[1];ph=np.angle((on*np.exp(-2j*np.pi*t*b/60)).sum());first=(-ph/(2*np.pi)*60/b)%(60/b)
    low=S[:,1:7].sum(1);tt=np.arange(n)*H/R
    db=lambda v,a,z:20*np.log10(np.sqrt((v[(tt>=a)&(tt<z)]**2).mean())+1e-6)
    A=S.sum(1);print(f"{f} {len(x)/R:.1f}s bpm {b:.2f} beat {first:.3f} strength {best[0]/on.sum():.2f}")
    print('  low  ',' '.join(f"{db(low,a,a+2):4.0f}" for a in range(0,int(len(x)/R)-1,2)));print('  whole',' '.join(f"{db(A,a,a+2):4.0f}" for a in range(0,int(len(x)/R)-1,2)))
    j=[db(low,a,a+1)-db(low,max(0,a-1),a) for a in np.arange(1,min(30,len(x)/R-2),.25)];k=np.argsort(j)[::-1][:3];print('  falls',', '.join(f"{1+i*.25:.2f}s +{j[i]:.0f}dB" for i in k))
