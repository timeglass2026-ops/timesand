"""The drive: cut-out Grandpa (young) with real joints: steers, leans, brakes. python3 car.py test t... | all"""
import sys,os,math; sys.path[:0]=['/tmp/m2/engine','/tmp/r/engine']
import cv2,numpy as np,skia
from mesh import *
from anim.living_still import spring
from multiprocessing import Pool
FPS=60; D=3.22; PRE=60; POST=75; OUT='/tmp/s1/gp/plate/'
S_=lambda f,z,*k:spring([(a+1,b) for a,b in k],7.0,FPS,f,z)
val=lambda c,t:float(c[min(len(c)-1,max(0,int(round((t+1)*FPS))))])
A3=lambda *c:np.array(c,np.float32)
BRK=1.75
class Car:
    def __init__(s):
        k=s.k=3; e=cv2.imread('gen/a_cempty_1_big.png'); o=cv2.imread('/tmp/s1/gp/s4_inside_2_big.png'); z=np.load('mk_c.npz'); hm,bm=np.load('/tmp/s1/gp/mk_car.npz').values(); el=lambda n:cv2.getStructuringElement(2,(n,n))
        small=cv2.imread('gen/a_cempty_1.png')
        # windows
        win=np.zeros((1344,768),np.uint8)
        for p in ([(0,140),(120,190),(296,262),(308,275),(309,300),(200,545),(180,566),(100,574),(55,588),(0,590)],[(358,322),(366,300),(385,284),(420,272),(500,260),(768,247),(768,611),(374,608),(366,600)],[(352,330),(362,600),(246,597),(247,570)]): cv2.fillPoly(win,[np.array(p,np.int32)],1)
        mir=np.zeros_like(win); cv2.fillPoly(mir,[np.array([(303,530),(312,526),(334,527),(342,545),(342,594),(312,599),(301,560)],np.int32)],1); win=win&(1-mir)
        wf=win.astype(np.float32); f=small.astype(np.float32); hs=cv2.GaussianBlur(f*wf[...,None],(0,0),7)/np.maximum(cv2.GaussianBlur(wf,(0,0),7),.02)[...,None]
        s.hp=np.clip(f-hs,-60,130)*wf[...,None]/255
        # wheel out of the cabin
        wh=cv2.dilate(z['wh'],el(9)); fl=cv2.dilate(z['fl'],el(9)); cab=small.copy()
        if os.path.exists('gen/a_cclean_1.png'): c=cv2.imread('gen/a_cclean_1.png'); m=cv2.GaussianBlur(cv2.dilate(fl,el(31)).astype(np.float32),(0,0),6)[...,None]; cab=(cab*(1-m)+c*m).astype(np.uint8)
        else: cab=cv2.inpaint(cab,fl,9,cv2.INPAINT_TELEA)
        cab=cv2.inpaint(cab,cv2.dilate(z['rim']|z['sp'],el(9)),7,cv2.INPAINT_TELEA); B=cv2.resize(cab,(768*k,1344*k),interpolation=cv2.INTER_CUBIC); m=cv2.resize(cv2.GaussianBlur((wh|fl).astype(np.float32),(0,0),1.5),(768*k,1344*k))[...,None]; cabin=(e*(1-m)+B*m).astype(np.uint8)
        s.cabin=Piece(rgba(cabin,1-win,.6),k,step=60,crop=False)
        s.rim=Piece(rgba(e,cv2.erode(z['rim'],el(3)),.6),k); s.sp=Piece(rgba(e,z['sp'],.6),k)
        (cx,cy),(a,b),an=((210.25,706.7),(181.7,289.0),151.4); r=math.radians(an); R=np.array([[math.cos(r),-math.sin(r)],[math.sin(r),math.cos(r)]]); s.A=R@np.diag([a/2,b/2]); s.C=np.array([cx,cy]); s.cam0=(392,640)
        # him
        sm=lambda m,q=2.4:(cv2.GaussianBlur(m.astype(np.float32),(0,0),q)>.5).astype(np.uint8); hm,bm=sm(hm),sm(bm); nb=np.zeros_like(hm); cv2.fillPoly(nb,[np.array([(536,618),(600,592),(645,570),(680,545),(768,560),(768,700),(530,700)],np.int32)],1); hm=hm&(1-(cv2.dilate(bm,el(9))&nb)); near=sm(z['near']); far=z['far'].copy(); far[:,452:]=0; cv2.fillPoly(far,[np.array([(425,752),(470,742),(500,700),(560,690),(570,840),(500,856),(425,846)],np.int32)],1); far=sm(far); full=(bm|near)&(1-hm); low=np.zeros_like(full); cv2.fillPoly(low,[np.array([(0,1344),(0,880),(300,930),(500,1000),(720,960),(768,960),(768,1344)],np.int32)],1)
        tor=full.copy(); tor[:,:430]=0; hl=np.zeros_like(tor); cv2.fillPoly(hl,[np.array([(430,700),(470,735),(462,800),(440,860),(430,860)],np.int32)],1); tor=tor&(1-(hl&far)); fillm=cv2.dilate(near,el(7))
        ob=o.astype(np.float32); m=cv2.resize(cv2.GaussianBlur((fillm&(1-0)).astype(np.float32),(0,0),2),(768*k,1344*k))[...,None]; dark=A3(13,11,13); coat=ob*(1-m)+dark*m
        tor=tor|(near&(np.indices(near.shape)[1]>470)); pl=np.zeros_like(tor); cv2.fillPoly(pl,[np.array([(500,860),(700,700),(768,760),(768,1060),(480,1060),(455,900)],np.int32)],1); tor=(tor|(pl&full)); tor[1040:]=0
        s.HIP=(640,1010); s.torso=Piece(rgba(coat.astype(np.uint8),tor,.7),k,skin=lambda p:s.fall(p,(640,985),(600,840)))
        leg=(full&(1-near)); leg[:870]=0; leg=(leg|(near&low))&(1-cv2.dilate(z['fl'],el(3))); lk=np.zeros_like(leg); cv2.fillPoly(lk,[np.array([(105,1010),(150,945),(260,915),(420,985),(600,1030),(640,1130),(500,1130),(300,1040),(130,1040)],np.int32)],1); leg=leg|lk; fm=cv2.resize(cv2.GaussianBlur((cv2.dilate(z['fl'],el(21))).astype(np.float32),(0,0),3),(768*k,1344*k))[...,None]; coat=coat*(1-fm)+dark*fm; s.legs=Piece(rgba(coat.astype(np.uint8),leg,.7),k,step=40)
        s.NECK=(645,590); s.head=Piece(rgba(o,hm,.6),k,skin=lambda p:s.capw(p))
        oo=cv2.imread('/tmp/s1/gp/s4_inside_2.png'); q=np.median(oo[572:592,585:625].reshape(-1,3),0); s.skin=skia.Color(int(q[2]),int(q[1]),int(q[0])); print('skin',q); s.S,s.E,s.G,s.W=(668,745),(520,965),(188,768),(292,862)
        def arm(p):
            w=along(s.S,(530,950),45)(p); h=along(s.E,(300,868),16)(p); lo=w[:,1:]*0+np.maximum(w[:,1:],(p[:,:1]<470)); up=1-lo; ha=lo*h[:,1:]; return np.concatenate([up,lo-ha,ha],1)
        s.near=Piece(rgba(o,near,.7),k,step=8,skin=arm)
        s.S2,s.E2,s.G2=(585,690),(468,800),(284,688)
        s.far=Piece(rgba(o,far,.7),k,step=8,skin=lambda p:along(s.S2,(s.E2[0]+8,s.E2[1]-4),30)(p))
        s.fl=Piece(rgba(e,z['fl'],.6),k,step=12,skin=lambda p:np.stack([1-np.clip((p[:,0]-10)/480,0,1),np.clip((p[:,0]-10)/480,0,1)],1).astype(np.float32))
        # the street outside, out of focus
        st=cv2.imread('gen/a_xstreet_1.png') if os.path.exists('gen/a_xstreet_1.png') else cv2.resize(cv2.flip(cv2.imread('/tmp/s1/gp/s3_car_1.png'),1),(1344,768))
        s.street=cv2.GaussianBlur(np.hstack([st,cv2.flip(st,1)]),(0,0),5)
        # acting
        s.q=dict(th=S_(1.7,.68,(-1,4),(.13,4),(.40,-46),(.52,-46),(.88,40),(1.02,36),(1.5,-20),(BRK,-6),(2.0,0),(5,0)),
          lean=S_(1.9,.62,(-1,-2),(0,-2),(.15,-8),(.5,3),(.9,-7),(1.5,-3),(BRK-.01,-3),(BRK+.10,-15),(BRK+.17,-15),(2.12,5),(2.35,1.5),(2.8,-3),(5,-4)),
          head=S_(2.3,.6,(-1,1),(.05,1),(.32,-7),(.55,-5),(.82,6),(1.05,4),(1.5,-3),(BRK,-3),(BRK+.13,-17),(2.12,8),(2.3,1),(2.42,1),(2.8,-13),(5,-15)),
          cap=S_(2.6,.32,(-1,0),(BRK,0),(BRK+.12,-5),(2.05,4),(2.3,0),(5,0)), slide=S_(1.6,.9,(-1,0),(2.28,0),(2.72,34),(5,36)),slide2=S_(1.6,.9,(-1,0),(2.36,0),(2.8,-20),(5,-22)),
          flx=S_(1.9,.75,(-1,0),(BRK+.02,0),(BRK+.25,-78),(2.2,-70),(5,-70)),flr=S_(2.4,.28,(-1,0),(.2,0),(.45,3),(.9,-4),(1.5,1),(BRK+.02,0),(BRK+.16,-15),(2.05,5),(2.3,0),(5,0)))
        s.pos=np.cumsum([0 if t<0 else 0 for t in range(1)]); v=[1.0 if i/240-1<BRK else max(0,1-(i/240-1-BRK)/.17) for i in range(240*8)]; s.dist=np.cumsum(np.array(v)/240)
    def fall(s,p,a,b):
        u=np.clip((a[1]-p[:,1])/(a[1]-b[1]),0,1); u=u*u*(3-2*u); return np.stack([1-u,u],1).astype(np.float32)
    def capw(s,p):
        u=np.clip((455-p[:,1]+.12*(p[:,0]-560))/22,0,1); return np.stack([1-u,u],1).astype(np.float32)
    def wheel(s,d):
        r=math.radians(d); M=s.A@np.array([[math.cos(r),-math.sin(r)],[math.sin(r),math.cos(r)]])@np.linalg.inv(s.A); t=s.C-M@s.C; return np.c_[M,t].astype(np.float32)
    def frame(s,t):
        if 1.10<=t<BRK-.02:
            if not hasattr(s,'ext'): from ext import Ext; s.ext=Ext()
            return s.ext.frame(t)
        a=lambda n:val(s.q[n],t); go=1.0 if t<BRK else max(0,1-(t-BRK)/.17); dist=s.dist[int(np.clip((t+1)*240,0,len(s.dist)-1))]
        jx=go*1.3*(math.sin(t*57)+.5*math.sin(t*91+1)); jy=go*1.8*(math.sin(t*49+2)+.6*math.sin(t*83)); hit=math.exp(-((t-BRK-.12)/.05)**2)*6
        u=ss(-.4,3.8,t); cam=camera(395+22*u-hit*1.5,648-28*u+jy*.5,735-85*u,.7*math.sin(t*3.2)*go-.9*math.exp(-((t-BRK-.14)/.09)**2))
        # outside
        sp=1500; h,w=H//2,W//2; s2=cam*.5; bg=np.zeros((h,w,3),np.float32)
        for lay,(sc,vel,y0,al) in enumerate(((.92,420,90,1.0),)):
            off=(vel*3.2*dist)%2688; M=s2@np.array([[sc,0,off-2688*1.0],[0,sc,-40],[0,0,1]]); im=cv2.warpAffine(s.street,M[:2],(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); bg=im.astype(np.float32)/255
        if go>.05: n=max(3,int(95*go))|1; bg=cv2.blur(bg,(n,1))
        gx=np.arange(w,dtype=np.float32)[None]; gy=np.arange(h,dtype=np.float32)[:,None]
        for i in range(7):                                                      # near street lamps rush by, out of focus
            x=((i*.143+.05*math.sin(i*7))*2600+2300*dist)%2600-900; y=300+34*math.sin(i*3.1); px,py=s2@np.array([x,y,1]); r=30+8*(i%3); st=1+4.2*go
            e=np.exp(-(((gx-px)/(r*st))**2)**1.5)*np.exp(-(((gy-py)/r)**2)**1.5)*(.62/(1+2.2*go))+.13*np.exp(-((gx-px)/(r*2.2*st))**2)*np.exp(-((gy-py)/(r*2.6))**2); bg+=e[...,None]*(A3(.18,.55,1.0) if i%4 else A3(.10,.14,.95))
        hp=cv2.warpAffine(s.hp,(s2)[:2],(w,h),flags=cv2.INTER_AREA); slan=np.sin((gx*.75+gy*.5+dist*700)*.42)*np.sin(gy*.09+gx*.031-t*38); bg=np.minimum(bg*.8,.75)+hp*1.15+(np.clip(slan-.72,0,1)*.22)[...,None]
        A,sf,c=canvas(); A[...,:3]=cv2.resize((np.clip(bg,0,1)*255).astype(np.uint8),(W,H),interpolation=cv2.INTER_LINEAR)
        s.cabin.put(c,[I23],cam)
        # wheel
        th=a('th'); Mw=s.wheel(th); s.rim.put(c,[I23],cam); s.sp.put(c,[Mw],cam)
        # body
        br=math.sin(t*2*math.pi/2.6)*1.6+ (2.2*max(0,math.sin((t-2.0)*5.2)) if t>2.0 else 0); L=a('lean'); Mt=mul(np.array([[1,0,jx*.5],[0,1,jy-br*.5]],np.float32),rot(L,s.HIP))
        G2=at(s.wheel(th+a('slide2')),s.G2); f1,f2=reach(s.S2,s.E2,s.G2,at(Mt,s.S2),G2); s.far.put(c,[f1,f2],cam)
        s.legs.put(c,[np.array([[1,0,0],[0,1,jy*.35]],np.float32)],cam); N=at(Mt,s.NECK); Mh=mul(rot(a('head')+.15*th*.2,N),Mt); nk=skia.Path(); P=[at(Mt,p) for p in((545,670),(600,665),(655,622),(668,592))]+[at(Mh,p) for p in((652,572),(600,560),(540,600),(548,640))]; P=[cam@np.array([*p,1]) for p in P]; nk.addPoly([skia.Point(*[float(v) for v in p]) for p in P],True); c.drawPath(nk,skia.Paint(AntiAlias=True,Color=s.skin)); s.torso.put(c,[np.array([[1,0,0],[0,1,jy*.5]],np.float32),Mt],cam)
        Mc=mul(rot(a('cap'),at(Mh,(600,440))),Mh); s.head.put(c,[Mh,Mc],cam)
        G=at(s.wheel(th-a('slide')),s.G); n1,n2=reach(s.S,s.E,s.G,at(Mt,s.S),G); Mhand=mul(rot(.35*(th-a('slide')),G),n2); s.near.put(c,[n1,n2,Mhand],cam)
        fx=a('flx'); fr=a('flr'); s.fl.put(c,[np.array([[1,0,fx],[0,1,jy*.4]],np.float32),mul(np.array([[1,0,fx],[0,1,jy*.9]],np.float32),rot(fr,(120,1170)))],cam)
        for i in range(3):                                                      # petals thrown by the brake
            d=t-BRK-.08-.03*i
            if d>0:
                x=250+40*i-(230+60*i)*d*math.exp(-d*.9); y=1050-20*i-(330+70*i)*d+620*d*d; X,Y=cam@np.array([x,min(y,1230),1]); p=skia.Paint(AntiAlias=True,Color=skia.Color(*[(196,40,52),(232,120,40),(210,120,170)][i])); q=skia.Paint(AntiAlias=True,Color=skia.Color(14,10,12),Style=skia.Paint.kStroke_Style,StrokeWidth=3); c.save(); c.translate(X,Y); c.rotate(400*min(d,.6)+40*i); r=skia.Rect.MakeLTRB(-13,-7,13,7); c.drawOval(r,p); c.drawOval(r,q); c.restore()
        sf.flushAndSubmit() if hasattr(sf,'flushAndSubmit') else None
        im=A[...,:3].astype(np.float32)/255
        # their light runs over him
        ph=(dist*1.55)%1; X=np.arange(W,dtype=np.float32)[None]; g=np.exp(-((X-(-350+1900*ph))/190)**2)*.42*go; im=im*(1+g)[...,None]
        yy=np.arange(H,dtype=np.float32)[:,None]; im*=(1-.30*np.clip(((X-W/2)/(W*.75))**2+((yy-H*.47)/(H*.68))**2,0,1)**1.3)[...,None]; im=im*A3(.95,1.0,1.10)
        b=cv2.resize(np.clip(im-.55,0,1),(W//4,H//4),interpolation=cv2.INTER_AREA); im+=.35*cv2.resize(cv2.GaussianBlur(b,(0,0),12),(W,H)); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
_c=None
def job(a):
    global _c; cv2.setNumThreads(1); t,o=a; _c=_c or Car(); cv2.imwrite(o,_c.frame(t),[1,95]); return o
if __name__=='__main__':
    if sys.argv[1]=='test':
        T=[float(x) for x in sys.argv[2:]]
        with Pool(3) as p: p.map(job,[(t,f'/tmp/s1/an/c_{t:.2f}.jpg') for t in T],1)
        cv2.imwrite('m.png',np.hstack([cv2.resize(cv2.imread(f'/tmp/s1/an/c_{t:.2f}.jpg'),(450,800),interpolation=cv2.INTER_AREA) for t in T]))
    else:
        with Pool(4) as p:
            for _ in p.imap_unordered(job,[((i-PRE)/FPS,OUT+'5_%04d.jpg'%i) for i in range(int(D*FPS)+PRE+POST)],6): pass
