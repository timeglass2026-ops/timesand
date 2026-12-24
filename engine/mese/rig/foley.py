"""small sounds for the new movements, laid quietly over the finished mix (the approved mix itself stays as it is)"""
import sys,wave; sys.path[:0]=['/tmp/m2/engine']
import numpy as np
SR=48000; rg=np.random.default_rng(7)
def band(x,lo,hi):
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); F*=1/(1+(lo/np.maximum(f,1))**4)*1/(1+(f/hi)**4); return np.fft.irfft(F,len(x))
def env(n,a,d): t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-np.maximum(0,t-a)/d)
unit=lambda x:x/np.abs(x).max()
def noise(d,lo,hi,a,dc): n=int(d*SR); return unit(band(rg.normal(0,1,n),lo,hi)*env(n,a,dc))
def skid(): n=int(.7*SR); t=np.arange(n)/SR; f=np.cumsum(1150-420*t+30*np.sin(2*np.pi*31*t))/SR; return unit((np.sin(2*np.pi*f)*.35+band(rg.normal(0,1,n),700,2600)*1.6)*env(n,.03,.20))
def step(): return unit(noise(.22,60,420,.003,.035)+.35*noise(.22,900,3000,.002,.012))
def flowers(): return unit(noise(.4,90,500,.004,.05)+.7*noise(.4,1800,6000,.01,.09))
def hiss(): n=int(.8*SR); x=band(rg.normal(0,1,n),2500,9000)*env(n,.02,.22); c=(rg.random(n)>.9993)*rg.normal(0,1,n)*env(n,.02,.3); return unit(x+8*band(c,1500,9000))
def cloth(d=.35): return noise(d,700,3800,d*.35,d*.22)
def pen(): 
    n=int(1.35*SR); t=np.arange(n)/SR; return unit(band(rg.normal(0,1,n),2200,6500)*(.35+.65*np.abs(np.sin(2*np.pi*3.1*t)))*np.minimum(1,t/.05)*np.minimum(1,(1.35-t)/.05))
S=[0,4.1,8.42,12.52,17.27,19.85,23.07,25.49,30.44]
EV=[(0,.10,cloth,.05),(0,1.72,lambda:cloth(.5),.03),(1,.05,cloth,.04),(2,.35,lambda:cloth(1.1),.05),(2,1.60,cloth,.04),(2,1.90,step,.16),(3,.05,pen,.035),(3,3.05,pen,.04),(3,1.50,cloth,.04),(4,1.62,cloth,.035),(5,1.74,skid,.085),(6,.30,step,.13),(6,.70,step,.13),(6,2.20,flowers,.20),(8,1.36,hiss,.11),(8,2.15,cloth,.05)]
if __name__=='__main__':
    w=wave.open('/tmp/s1/mix.wav'); p=w.getparams(); x=np.frombuffer(w.readframes(p.nframes),np.int16).reshape(-1,2).astype(np.float64)/32768
    for k,t,f,g in EV: y=f()*g; i=int((S[k]+t)*SR); n=min(len(y),len(x)-i); x[i:i+n]+=y[:n,None]
    print('peak',np.abs(x).max()); o=wave.open('/tmp/s1/mix2.wav','wb'); o.setparams(p); o.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
