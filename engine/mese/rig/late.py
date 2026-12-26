"""Too late: he walks in from behind (weight, coat, flowers), stops, the light goes out, his shoulders drop, the flowers fall"""
import sys,os,math; sys.path[:0]=['/tmp/m2/engine','/tmp/r/engine']
import cv2,numpy as np,skia
from mesh import *
from anim.living_still import spring
FPS=60; A3=lambda *c:np.array(c,np.float32)
S_=lambda f,z,*k:spring([(a+1.5,b) for a,b in k],7.0,FPS,f,z)
def val(c,t):
    x=min(len(c)-1.001,max(0,(t+1.5)*FPS)); i=int(x); return float(c[i]+(c[i+1]-c[i])*(x-i))
OFF=1.46; DROP=1.86
class Late:
    def __init__(s):
        k=s.k=3; o=cv2.imread('/tmp/s1/gp/s3_late_1_big.png'); z=np.load('mk_l.npz'); el=lambda n:cv2.getStructuringElement(2,(n,n)); sm=lambda m,q=2.0:(cv2.GaussianBlur(m.astype(np.float32),(0,0),q)>.5).astype(np.uint8)
        e=cv2.imread('gen/a_lempty_1_big.png') if os.path.exists('gen/a_lempty_1_big.png') else None
        man=sm(z['man'],1.5); arm,arm2=sm(z['arm']),sm(z['arm2']); lg,lg2=sm(z['lg'],1.2),sm(z['lg2'],1.2); fl=z['fl'].copy(); fl[985:,222:]=0; fl[1026:]=0; Y,X=np.indices(man.shape)
        if e is None: e=cv2.resize(cv2.inpaint(cv2.imread('s3_late_1.png'),cv2.dilate(man|fl,el(13)),7,cv2.INPAINT_TELEA),(768*k,1344*k),interpolation=cv2.INTER_CUBIC)
        s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        head=man*(Y<478); coat=man*(Y>=462)*(Y<1008); coat=coat&(1-((arm|arm2)&((X<262)|(X>512)))); coat&=1-((lg|lg2)&(Y>992)); a1=arm|((man>0)&(X<272)&(Y>530)&(Y<862)).astype(np.uint8)*0
        s.head=Piece(rgba(o,sm(head,1.2),.6),k,step=10); s.coat=Piece(rgba(o,sm(coat,1.2),.6),k,step=14,skin=lambda p:s.sk(p))
        s.S,s.E,s.Ha=(272,548),(246,690),(248,838); s.S2,s.E2,s.Ha2=(498,548),(522,690),(512,830)
        s.arm=Piece(rgba(o,arm,.6),k,step=9,skin=along(s.S,s.E,50)); s.arm2=Piece(rgba(o,arm2,.6),k,step=9,skin=along(s.S2,s.E2,50))
        dark=lambda im:im
        s.l1=Piece(rgba(o,cv2.dilate(lg,el(3)),.6),k,step=10); s.l2=Piece(rgba(o,cv2.dilate(lg2,el(3)),.6),k,step=10)
        s.GR=(246,846); s.fl=Piece(rgba(o,fl,.6),k,step=11,skin=lambda p:np.stack([1-np.clip((p[:,1]-850)/150,0,1),np.clip((p[:,1]-850)/150,0,1)],1).astype(np.float32))
        s.q=dict(body=S_(1.6,.8,(-1.5,0),(.66,0),(.82,-6),(1.0,0),(1.52,0),(1.78,14),(6,16)),head=S_(1.7,.75,(-1.5,2),(.7,2),(1.0,-7),(1.55,-7),(1.86,16),(6,18)),tilt=S_(1.4,.8,(-1.5,0),(.75,0),(1.05,4),(1.6,4),(2.0,-3),(6,-3)),
          a1=S_(1.5,.42,(-1.5,0),(.68,0),(.72,0),(1.52,0),(1.75,3),(DROP+.02,3),(DROP+.12,-4),(2.3,1),(6,1)),a2=S_(1.5,.45,(-1.5,0),(1.55,0),(1.85,-3),(6,-2)),hem=S_(1.35,.26,(-1.5,0),(.7,0),(.71,13),(.9,0),(6,0)))
        r=np.random.default_rng(6); s.pt=r.random((7,6))
    def sk(s,p):
        u=np.clip((p[:,1]-640)/360,0,1)**1.5; sh=np.clip((620-p[:,1])/120,0,1); return np.stack([1-u,u],1).astype(np.float32)
    def walk(s,t):
        """0..1 blend of walking, hips, feet: planted feet at .30 and .70"""
        w=1-ss(.62,.86,t); ph=(t-.30)/.40; return w,ph
    def frame(s,t):
        a=lambda n:val(s.q[n],t); w,ph=s.walk(t); u=ss(-.5,3.4,t); cam=camera(378-6*u,684+8*u,734-88*u)
        go=max(0.0,.74-t); d=go/.8; sc=1.0+.115*min(d,1.6); oy=78*min(d,1.6); swing=math.sin(math.pi*ph); bob=abs(math.sin(math.pi*ph)); side=6.5*w*math.cos(math.pi*ph)   # left foot up while ph 0..1 even
        F=(386,1120); G=np.array([[sc,0,F[0]*(1-sc)+side*sc],[0,sc,F[1]*(1-sc)+oy]],np.float32); Gs=np.array([[sc,0,F[0]*(1-sc)],[0,sc,F[1]*(1-sc)+oy]],np.float32)
        A,sf,c=canvas(); s.bg.put(c,[I23],cam)
        on=1.0 if t<OFF else (.35 if t<OFF+.034 else 0.0); br=1.5*math.sin(t*2.4)
        # shadow towards us
        p0=[cam@np.array([*at(Gs,q),1]) for q in((300,1135),(470,1135),(620,1344),(150,1344))]; sp=skia.Path(); sp.addPoly([skia.Point(float(x),float(y)) for x,y in p0],True); c.drawPath(sp,skia.Paint(AntiAlias=True,Color=skia.Color(0,0,0,int(150*on+50)),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,16)))
        # legs: the free foot rises and swings, the other carries him
        def leg(piece,cx,f):
            lift=w*max(0,f); L=np.array([[1,0,0],[0,1-.17*lift,(1-(1-.17*lift))*990-30*lift]],np.float32); piece.put(c,[mul(Gs,mul(np.array([[1,0,side*.35],[0,1,0]],np.float32),L))],cam)
        leg(s.l1,330,math.sin(math.pi*ph)); leg(s.l2,440,-math.sin(math.pi*ph))
        by=a('body')-br*.6-7*w*bob; tw=2.4*w*math.sin(math.pi*ph+.4); hs=a('hem')+10*w*math.sin(math.pi*ph-.9)
        Mb=mul(G,mul(np.array([[1,0,0],[0,1,by]],np.float32),rot(.7*w*math.cos(math.pi*ph),(386,980)))); Mh=mul(G,np.array([[1,0,hs],[0,1,by*.15]],np.float32))
        N=(386,470); s.head.put(c,[mul(Mb,mul(np.array([[1,0,0],[0,1,a('head')-2.2*w*bob]],np.float32),rot(a('tilt')+1.2*w*math.cos(math.pi*ph+.5),N)))],cam)
        s.coat.put(c,[Mb,Mh],cam)
        sw=w*math.sin(math.pi*ph)
        def arm(P,S,E,ang,z):
            U=mul(Mb,rot(ang,S)); L=mul(U,rot(ang*.8,E)); P.put(c,[U,L],cam); return L
        # arms swing: seen from behind they shorten and lift a little
        L2=arm(s.arm2,s.S2,s.E2,a('a2')-2.5*sw-1.5*w,0); fs=5*w*math.sin(math.pi*ph-1.1)
        a1=a('a1')+3.2*sw+1.5*w
        L1=mul(mul(Mb,rot(a1,s.S)),rot(a1*.8,s.E)); GR=at(L1,s.GR)
        if t<DROP:
            fa=-.7*a1+fs+3*val(s.q['a1'],t-.12); Fm=mul(rot(fa,s.GR,GR,sc),I23); Ft=mul(rot(fa*1.9,s.GR,GR,sc),I23)
        else:
            L0=mul(mul(Mb,rot(3,s.S)),rot(2.4,s.E)); g0=at(L0,s.GR); v=t-DROP; land=.335; yl=.5*3500*min(v,land)**2; b=v-land; hop=(9*max(0,math.sin(math.pi*b/.16)) if 0<b<.16 else 0); fa=3+ 62*ss(0,land+.02,v); sq=1-.12*math.exp(-((v-land-.03)/.03)**2)
            Fm=rot(fa,s.GR,(g0[0]+34*ss(0,land,v),g0[1]+yl-hop)); Fm=Fm.copy(); Fm[1]*=1; Ft=mul(rot(10*math.exp(-max(0,b)*7)*math.cos(max(0,b)*30) if b>0 else -8*v/land,at(Fm,(215,950))),Fm)
        s.fl.put(c,[Fm,Ft],cam); s.arm.put(c,[mul(Mb,rot(a1,s.S)),L1],cam)
        for i,q in enumerate(s.pt):                                              # petals
            v=t-DROP-.04-.05*q[0]
            if v>0:
                x=225+90*(q[1]-.5)+(60*(q[2]-.5))*v*3+10*math.sin(v*6+6*q[3]); y=min(900+90*q[4]+(190+90*q[5])*v+320*v*v*.5,1150+34*q[0]); X,Y=cam@np.array([x,y,1]); c.save(); c.translate(float(X),float(Y)); c.rotate(360*q[1]+(260*v if y<1150 else 0)); r=skia.Rect.MakeLTRB(-11,-6,11,6); c.drawOval(r,skia.Paint(AntiAlias=True,Color=skia.Color(*[(150,28,40),(214,120,40),(190,160,176)][i%3]))); c.drawOval(r,skia.Paint(AntiAlias=True,Color=skia.Color(10,8,10),Style=skia.Paint.kStroke_Style,StrokeWidth=2.5)); c.restore()
        im=A[...,:3].astype(np.float32)/255; hx,hy=cam@np.array([544,516,1]); xx=np.arange(0,W,2,dtype=np.float32)[None]; yy=np.arange(0,H,2,dtype=np.float32)[:,None]
        bm=np.clip(1-np.abs(xx-hx)/(18+.17*np.clip(yy,0,None)),0,1)*np.clip((hy+70-yy)/50,0,1)*.13*(1+.05*math.sin(t*3)); st=np.exp(-((xx-hx)**2+(yy-hy)**2)/80**2)
        im=im+cv2.resize((bm*on+.10*st*(1-on)).astype(np.float32),(W,H))[...,None]*A3(.28,.62,1.0); S0=cv2.resize(st.astype(np.float32),(W,H))[...,None]
        im=im*((.50+.50*on)*(1+.25*S0*on+.5*S0*(1-on)))*(A3(1,1,1)*on+(1-on)*A3(1.30,1.02,.82))
        for i in range(26):
            x=(i*.382%1*W+20*math.sin(t*.6+i)); y=(i*.618%1*H-t*(9+i%5*5))%H; 
            if 6<x<W-7 and 6<y<H-7: im[int(y)-1:int(y)+2,int(x)-1:int(x)+2]+=.10*(.4+.6*on)
        X=np.arange(W,dtype=np.float32)[None]; y=np.arange(H,dtype=np.float32)[:,None]; im*=(1-.30*np.clip(((X-W/2)/(W*.75))**2+((y-H*.47)/(H*.68))**2,0,1)**1.3)[...,None]; im=im*A3(.93,1.0,1.12)
        b=cv2.resize(np.clip(im-.55,0,1),(W//4,H//4),interpolation=cv2.INTER_AREA); im+=.35*cv2.resize(cv2.GaussianBlur(b,(0,0),12),(W,H)); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    e=Late(); T=[float(x) for x in sys.argv[1:]]; cv2.imwrite('m.png',np.hstack([cv2.resize(e.frame(t),(330,587),interpolation=cv2.INTER_AREA) for t in T]))
