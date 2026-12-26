import sys,time,wave
sys.path.insert(0,'engine')
import cairo, numpy as np
from anim import text
from anim.film import Film,_bufs,talk_envelope
text.ensure_fonts()
KSIT={"yaw":-38,"nod":-8,"lx":-.070,"ly":.215,"rx":.066,"ry":.225,"body":-18,"face":"neutral"}
G1=[[-1,{"yaw":26,"nod":26,"slump":.55,"face":"sad","tilt":-3}],
    [.35,{"yaw":14,"nod":4,"slump":.15,"tilt":2},.35],
    [1.95,{"fx":.262,"fy":-.235,"palm":.95,"nod":11,"tilt":-5,"lean":-9},.35],
    [2.75,{"nod":4,"yaw":32}]]
K1=[[-1,KSIT],[1.0,{"tilt":7,"face":"worried"}],[2.35,{"nod":2,"yaw":-32,"face":"sad","open":0}]]
G2=[[-1,{"yaw":32,"nod":4,"slump":.15,"fx":.262,"fy":-.235,"palm":.95,"tilt":-5,"lean":-9,"face":"sad"}],
    [.05,{"yaw":54,"nod":8,"face":"smirk","fx":.292,"fy":-.128,"palm":0,"lean":-5,"tilt":3,"slump":0},.3],
    [1.85,{"puff":1.0,"lean":-9,"nod":3,"yaw":36},.35],[2.25,{"drag":1.0},.3],[2.68,{"drag":0},.2],
    [2.70,{"puff":0,"nod":-14,"yaw":26,"lean":-17,"face":"cool"},.3],[2.86,{"blow":1.0},.12],[3.6,{"blow":0},.25]]
K2=[[-1,dict(KSIT,tilt=7,nod=2,yaw=-32,face="sad",open=0)],[.30,{"face":"hopeful","nod":-12,"tilt":-3,"yaw":-40}],[.62,{"nod":4},.12],[.80,{"nod":-10},.12],[1.55,{"face":"surprised","open":.25,"lean":-6}]]
def shot(name,dur,narr,gold,gp,kid,cam,txt,**st):
    return {"name":name,"dur":dur,"keep":True,"tail":-.5,"narration":narr,"sub_gold":gold,"grain":.012,"vignette":.55,"cine":False,"vfx":[],
      "set":dict({"name":"parlor","len":dur+1,"gp":gp,"kid":kid},**st),"camera":{"drift":.5,"keys":cam},"text":txt}
S=[shot("punch",2.82,"One seat stayed empty. It was mine.",["empty."],G1,K1,[[0,[375,1000],1.80],[2.82,[425,1035],1.52,"sine_inout"]],[{"t":.3,"dur":2.4,"box":"ONE EMPTY SEAT.","gold":["EMPTY"]}],gp_blinks=[1.5]),
   shot("question",3.46,"Want to know what I was doing instead?",["instead?"],G2,K2,[[0,[575,1085],1.18],[3.46,[562,1050],1.28,"sine_inout"]],[{"t":.3,"dur":2.0,"box":"WHAT WAS I DOING?","gold":["DOING?"]}],puffs=[[2.88,.75,.36,-.11]])]
SPEC={"format":"film","title":"x","seed":41,"palette":"rose","silent":True,"tight":False,"shots":S,"cine":False}
WAV=None
def make():
    f=Film(SPEC,voice=False)
    f.durs=[2.82,3.46]; f.starts=[0,2.82]; f.total=6.28
    for sh in f.shots: sh.finalize(3.6)
    w=wave.open('/tmp/s1/d.wav'); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels())[:,0].astype(np.float32)/32768
    env=np.asarray(talk_envelope(x,48000))
    for sh,st in zip(f.shots,f.starts):
        def tk(t,st=st):
            i=(t+st)*100.0
            if i<0 or i>=len(env)-1: return 0.0
            k=int(i); return float(env[k]*(1-i+k)+env[k+1]*(i-k))
        sh.set.talk=tk
    import words
    words.fill(f)
    return f
if __name__=="__main__":
    f=make(); bf=_bufs()
    if sys.argv[1]=="s":
        for t in map(float,sys.argv[2:]):
            a=time.time(); s=f.render_frame(int(t*60),bf); s.write_to_png('/tmp/s1/g%05.2f.png'%t); print(t,round(time.time()-a,2))
    else:
        import subprocess
        a,b,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
        p=subprocess.Popen("ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1080x1920 -r 60 -i - -c:v libx264 -preset fast -crf 12 -threads 1 -pix_fmt yuv420p -vf scale=out_color_matrix=bt709:out_range=tv -colorspace bt709 -color_primaries bt709 -color_trc bt709".split()+[out],stdin=subprocess.PIPE)
        for i in range(a,b):
            s=f.render_frame(i,bf); s.flush(); p.stdin.write(bytes(s.get_data()))
        p.stdin.close(); p.wait()
