"""Grandpa from the front (the owner's own drawing): the arm reaches with elbow and wrist, he draws, breathes out, talks with the cigar, puts it out"""
import sys,os,math; sys.path[:0]=['/tmp/m2/engine','/tmp/r/engine','/tmp/s1/gp','/tmp/s1/an']
import cv2,numpy as np
import den
from den import *
from office import sheet,finish,motes,vig,tone,S_,val,A3
from mese.puppet import ELBOW,WRIST,TIP,Smoke
import mese.puppet as pu
L0=math.hypot(ELBOW[0]-WRIST[0],ELBOW[1]-WRIST[1]); A0=math.atan2(WRIST[1]-ELBOW[1],WRIST[0]-ELBOW[0])
def arm(wx,wy,ha,ex=0,ey=0):
    """wrist wanted at rest+(wx,wy), hand turned by ha, elbow drifts after it"""
    w=(WRIST[0]+wx,WRIST[1]+wy); g=(ELBOW[0]+.55*wx+ex,ELBOW[1]+.42*wy+ey); d=math.hypot(g[0]-w[0],g[1]-w[1]); E=(w[0]+(g[0]-w[0])*L0/d,w[1]+(g[1]-w[1])*L0/d); a=math.degrees(math.atan2(w[1]-E[1],w[0]-E[0])-A0); a=(a+180)%360-180
    return dict(arm=a,ax=E[0]-ELBOW[0],ay=E[1]-ELBOW[1],wrist=ha-a)
class Front(den.Scene):
    def __init__(s,name,k): s.name,s.k=name,k; s.pup(); s.pull=lambda t:0.0; s.blow=lambda t:0.0; s.q={}; s.ex=None; getattr(s,'k_'+name)()
    def pose(s,t):
        p=dict(breath=2.2+2.4*math.sin(t*1.95)); q=s.q
        for n in('nod','turn','tilt','hy','hx','lean','breath'):
            if n in q: p[n]=p.get(n,0)+val(q[n],t)
        g=lambda n:val(q[n],t) if n in q else 0; p.update(arm(g('wx')+1.5*math.sin(t*1.3),g('wy')+1.8*math.sin(t*1.7+1)-.8*p['breath'],g('ha')+.8*math.sin(t*1.9),g('ex'),g('ey')))
        j=talk(s.k,t); p['jaw']=min(1,1.3*j+s.blow(t)*.42); p['nod']=p.get('nod',0)+2.5*j; return p
    def dens(s,t): return cv2.imread(f'{G}sm/f_{s.name}/{min(int((s.t1-s.t0)*FPS),max(0,int(round((t-s.t0)*FPS)))):04d}.png',0)
    def smoke(s):
        d=f'{G}sm/f_{s.name}'; os.makedirs(d,exist_ok=True); q=s.p; Z=Smoke(FPS,seed=5 if s.name in('mine','now') else 2); n=int((s.t1-s.t0)*FPS)+2
        for i in range(-240,n):
            t=s.t0+max(0,i)/FPS; p=s.pose(t); o=s.out(t); s.jet(Z,q.mouth(p),s.blow(t) if i>=0 else 0.0); Z.step(i/FPS+10,q.tip(p),(.75+.5*s.pull(t))*o,q.mouth(p),s.blow(t) if i>=0 else 0.0,(.72,-.52))
            if i>=0: cv2.imwrite(f'{d}/{i:04d}.png',Z.image())
    out=lambda s,t:1.0
    def jet(s,Z,m,b):
        """the long breath of smoke: fast, narrow at the lips, rolling out where the star will stand"""
        if b<.02: return
        r=Z.r; n=int(3200*b); d=np.array([.69,-.724]); q=np.array([-d[1],d[0]]); u=r.normal(0,1,n); sp=(420+560*r.random(n)**.6)*(.55+.45*b); v=(d[None]*sp[:,None]+q[None]*(u*sp*.085)[:,None]).astype(np.float32); f=np.float32
        P=(np.array(m)[None]+q[None]*(u*4)[:,None]+v*(r.random(n)/60)[:,None]).astype(f); Z.P=np.vstack([Z.P,P]).astype(f); Z.V=np.vstack([Z.V,v]).astype(f); Z.age=np.concatenate([Z.age,np.zeros(n,f)]).astype(f); Z.kind=np.concatenate([Z.kind,np.ones(n,f)]).astype(f); Z.O=np.vstack([Z.O,r.normal(0,30,(n,2))+np.stack([60*u,30*u],1)]).astype(f)
    # -------------------------------------------- "mine": the cigar low, he looks away, says it, and brings the cigar up
    def k_mine(s):
        s.t0,s.t1=2.6,4.35; s.q=dict(wx=S_(1.5,.78,(-1.5,58),(3.45,58),(3.95,0),(6,0)),wy=S_(1.5,.72,(-1.5,150),(2.8,150),(3.0,128),(3.3,146),(3.45,146),(3.95,0),(6,0)),ha=S_(1.8,.6,(-1.5,14),(2.8,14),(3.0,3),(3.3,14),(3.5,20),(3.95,0),(6,0)),
            nod=S_(1.8,.68,(-1.5,12),(2.80,12),(3.02,-5),(3.3,0),(3.55,10),(4.0,6),(6,6)),turn=S_(1.35,.78,(-1.5,-12),(2.8,-12),(3.1,8),(3.5,4),(3.85,-9),(6,-9)),tilt=S_(1.2,.75,(-1.5,2),(2.8,2),(3.3,-3),(3.9,-4),(6,-4)),lean=S_(1.0,.85,(-1.5,.1),(2.8,.1),(3.4,.5),(6,.5)),hy=S_(1.2,.8,(-1.5,3),(2.8,3),(3.1,-3),(3.6,6),(6,6)))
    def mine(s,t): u=ss(2.4,4.6,t); return s.puppet(t,(652-22*u,610-8*u,700-90*u,20-36*u,10-14*u))
    # -------------------------------------------- draw, hold, and the smoke becomes a star
    def k_blow(s):
        s.t0,s.t1=2.05,4.45; s.pull=lambda t:float(ss(2.42,2.62,t)*(1-ss(2.88,3.02,t))); b=S_(3.2,1.0,(-1.5,0),(3.20,0),(3.32,1),(3.72,.75),(3.95,0),(6,0)); s.blow=lambda t:max(0,val(b,t))
        s.q=dict(wx=S_(1.8,.72,(-1.5,70),(2.0,66),(2.30,-6),(2.98,-6),(3.22,88),(6,96)),wy=S_(1.8,.7,(-1.5,110),(2.0,104),(2.30,2),(2.98,-2),(3.22,150),(6,158)),ha=S_(2.0,.55,(-1.5,12),(2.0,12),(2.32,-3),(2.98,-2),(3.12,12),(3.3,24),(6,17)),
            nod=S_(1.7,.7,(-1.5,4),(2.2,4),(2.45,7),(2.95,2),(3.10,4),(3.34,-17),(3.8,-15),(6,-9)),turn=S_(1.4,.78,(-1.5,0),(2.5,0),(3.0,3),(3.32,17),(6,14)),tilt=S_(1.3,.75,(-1.5,0),(2.9,1),(3.35,-4.5),(6,-3)),hy=S_(1.3,.8,(-1.5,2),(2.4,2),(2.95,-7),(3.2,-7),(3.7,3),(6,0)),breath=S_(1.2,.9,(-1.5,0),(2.4,0),(2.95,13),(3.18,13),(3.75,-3),(6,0)),lean=S_(1.1,.85,(-1.5,0),(2.4,0),(2.95,-.35),(3.6,.1),(6,.1)))
    def star(s,im,X0,Y0,t): return den.Scene.star(s,im,X0,Y0,3.35+(t-3.66)*1.45) if t>3.66 else im
    def blow_(s,t): u=ss(2.1,4.4,t); return s.puppet(t,(672+58*u,545-14*u,716-36*u,20-40*u,12-22*u),lambda im,X,Y:s.star(im,X,Y,t))
    # -------------------------------------------- fifty-two
    def k_now(s):
        s.t0,s.t1=-1.0,3.05; s.q=dict(wx=S_(1.4,.75,(-1.5,64),(.36,64),(.62,46),(1.0,66),(1.5,60),(1.75,72),(6,70)),wy=S_(1.6,.7,(-1.5,150),(.36,150),(.60,112),(1.0,146),(1.45,146),(1.62,126),(1.9,158),(6,160)),ha=S_(2.0,.5,(-1.5,14),(.36,14),(.56,-6),(.95,16),(1.45,14),(1.6,2),(1.9,20),(6,18)),
            nod=S_(1.7,.68,(-1.5,14),(.36,14),(.62,-5),(1.0,2),(1.45,1),(1.62,7),(1.95,3),(2.3,13),(6,15)),turn=S_(1.2,.8,(-1.5,-6),(.36,-6),(.75,8),(1.6,5),(2.3,-14),(6,-15)),tilt=S_(1.05,.8,(-1.5,2),(.4,2),(.9,-2),(1.9,-1),(2.4,-4.5),(6,-4.5)),hy=S_(1.1,.85,(-1.5,5),(.36,5),(.7,-4),(1.7,-1),(2.4,9),(6,9)),lean=S_(1.0,.85,(-1.5,.2),(.4,.2),(.9,-.2),(2.3,.4),(6,.4)))
    def now(s,t): u=ss(-.4,3.3,t); return s.puppet(t,(660-34*u,630-18*u,720-95*u,34-60*u,14-20*u))
    # -------------------------------------------- the tear
    def k_tear(s): 
        s.i_tear(); q=s.q; s.q={n:q[n] for n in('nod','turn','tilt','hy')}; s.t0,s.t1=2.6,5.3
        s.q=dict(wx=S_(1,.8,(-1.5,80),(6,80)),wy=S_(1,.8,(-1.5,190),(6,190)),ha=S_(1,.8,(-1.5,20),(6,20)),nod=S_(1.2,.8,(-1.5,9),(3.35,9),(3.55,5),(3.9,6),(4.28,6),(4.42,1),(4.62,12),(6,16)),turn=S_(1.0,.8,(-1.5,-13),(3.0,-13),(3.7,-5),(4.3,-5),(4.9,-10),(6,-10)),tilt=S_(.9,.85,(-1.5,-3),(3.1,-3),(4.2,-1.5),(5,-5),(6,-5)),hy=S_(1.5,.7,(-1.5,4),(3.4,4),(3.52,-1),(3.75,5),(4.25,5),(4.4,-2),(4.65,10),(6,11)))
    # -------------------------------------------- he puts the cigar out for the boy
    def k_deal(s):
        s.t0,s.t1=-1.0,2.0; tw=lambda t:1; s.out=lambda t:float(1)
        s.q=dict(wx=S_(1.5,.8,(-1.5,64),(.62,64),(.95,120),(1.2,170),(6,180)),wy=S_(1.6,.78,(-1.5,150),(.1,150),(.4,128),(.72,140),(1.15,330),(6,380)),ha=S_(1.9,.62,(-1.5,14),(.62,14),(.82,4),(1.15,26),(6,30)),
            nod=S_(1.7,.7,(-1.5,8),(.12,8),(.4,1),(.62,1),(.95,12),(1.36,17),(1.46,21),(1.7,15),(6,14)),turn=S_(1.2,.8,(-1.5,-8),(.12,-8),(.45,5),(.7,5),(1.15,17),(6,18)),tilt=S_(1.1,.8,(-1.5,-3),(.15,-3),(.6,0),(1.2,5),(6,5)),hy=S_(1.2,.8,(-1.5,6),(.15,6),(.5,-2),(1.2,5),(1.38,10),(6,8)),lean=S_(1.1,.85,(-1.5,.1),(.6,.1),(1.35,1.0),(6,1.0)))
    def deal(s,t): u=ss(.45,1.4,t); return s.puppet(t,(650+130*u,622+62*u,690+16*u,-20+20*u,8-6*u),lambda im,X,Y:s.sparks(im,X,Y,t))
    def ember(s,t): return den.Scene.ember(s,t)*(float(1-ss(3.40,3.52,t)) if s.name=='deal' else 1)
    def sparks(s,im,X0,Y0,t):
        v=t-9
        if v>0: a,b=s.p.tip(s.pose(t)); im=im*(1-.86*float(ss(0,.10,v))*np.exp(-((X0-a)**2+(Y0-b)**2)/24**2)[...,None])
        if not 0<v<.6: return im
        tip=s.p.tip(s.pose(1.42)); r=np.random.default_rng(4).random((22,4)); L=np.zeros(im.shape[:2],np.float32); k=1/(X0[0,1]-X0[0,0]); x0,y0=X0[0,0],Y0[0,0]
        for q in r:
            a=-math.pi*(.08+.84*q[0]); sp=130+260*q[1]; l=.16+.36*q[2]
            if v<l: x=tip[0]+math.cos(a)*sp*v; y=tip[1]+math.sin(a)*sp*v+520*v*v; x2=x-math.cos(a)*sp*.018; y2=y-(math.sin(a)*sp+1040*v)*.018; cv2.line(L,(int((x-x0)*k*16),int((y-y0)*k*16)),(int((x2-x0)*k*16),int((y2-y0)*k*16)),float(1-v/l),3,cv2.LINE_AA,4)
        g=cv2.GaussianBlur(cv2.resize(L,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(0,0),4); return im+(L+1.6*cv2.resize(g,(im.shape[1],im.shape[0])))[...,None]*A3(.15,.60,1.3)
    def frame(s,t): return finish(motes(vig({'blow':s.blow_}.get(s.name,getattr(s,s.name))(t)),t,3,34),t)
KEY=dict(mine=0,blow=1,now=7,tear=7,deal=8)
if __name__=='__main__':
    e=Front(sys.argv[1],KEY[sys.argv[1]])
    if sys.argv[2]=='smoke': e.smoke()
    else: sheet(e,[float(x) for x in sys.argv[2:]])
