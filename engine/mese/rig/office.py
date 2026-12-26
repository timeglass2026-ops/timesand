"""The deal: he signs in loops, looks at his watch, says two words into the phone, signs faster; the clock runs"""
import sys,os,math; sys.path[:0]=['/tmp/m2/engine','/tmp/r/engine','/tmp/s1/gp']
import cv2,numpy as np,skia
from mesh import *
from anim.living_still import spring
from story import tone,vig,motes,finish,talk,poly,gauss,A3,smp
FPS=60; NAME=5
S_=lambda f,z,*k:spring([(a+1.5,b) for a,b in k],7.5,FPS,f,z)
def val(c,t):
    x=min(len(c)-1.001,max(0,(t+1.5)*FPS)); i=int(x); return float(c[i]+(c[i+1]-c[i])*(x-i))
T_=lambda x,y:np.array([[1,0,x],[0,1,y]],np.float32)
el=lambda n:cv2.getStructuringElement(2,(n,n)); sm=lambda m,q=1.6:(cv2.GaussianBlur(m.astype(np.float32),(0,0),q)>.5).astype(np.uint8)
def pg(p): m=np.zeros((1344,768),np.uint8); cv2.fillPoly(m,[np.array(p,np.int32)],1); return m
def load(n): return cv2.imread(n)
def fill(big,small,m,r=5):
    """the drawing with a hole painted over from its edge"""
    f=cv2.inpaint(small,m,r,cv2.INPAINT_TELEA); k=big.shape[1]//768; M=cv2.resize(cv2.GaussianBlur(cv2.dilate(m,el(3)).astype(np.float32),(0,0),1),(big.shape[1],big.shape[0]))[...,None]; return (big*(1-M)+cv2.resize(f,(big.shape[1],big.shape[0]),interpolation=cv2.INTER_CUBIC)*M).astype(np.uint8)
OUT=2.72; UP=1.45
class Office:
    def __init__(s):
        k=s.k=3; im=load('/tmp/s1/gp/s4_off_2_big.png'); sm_=load('s4_off_2.png'); z=np.load('mk_o.npz'); z2=np.load('mk_o2.npz'); m={n:sm(z[n]) for n in z.files}; m.update({n:sm(z2[n]) for n in z2.files}); d=lambda q,n=5:cv2.dilate(q,el(n))
        # the clock without its hands, an empty dial
        s.c=(371,179); h=np.zeros((1344,768),np.uint8); cv2.circle(h,(570,178),63,1,-1); im=fill(im,sm_,h,9); 
        dial=np.zeros((1344,768),np.float32); cv2.circle(dial,s.c,40,1,-1); face=np.median(sm_[199:209,345:357].reshape(-1,3),0); M=cv2.resize(cv2.GaussianBlur(dial,(0,0),1),(2304,4032))[...,None]; clean=lambda q:(q*(1-M)+face.astype(np.float32)*M).astype(np.uint8); im=clean(im)
        man=m['bd']|m['hd']|m['ph']|m['la']|m['pen']|m['ra']; pen=pg([(398,942),(478,812),(494,816),(420,940)])
        n_='gen/a_onoarm_1'; o_=clean(fill(load(n_+'_big.png'),load(n_+'.png'),h,9)); o_s=cv2.resize(o_,(768,1344),interpolation=cv2.INTER_AREA); dk=cv2.resize(cv2.GaussianBlur(pg([(556,862),(640,850),(735,850),(735,916),(556,914)]).astype(np.float32),(0,0),1.5),(2304,4032))[...,None]; sc=cv2.resize(cv2.GaussianBlur(pg([(529,872),(562,862),(562,918),(518,918),(526,905)]).astype(np.float32),(0,0),1.5),(2304,4032))[...,None]; o_=(o_*(1-sc)+np.median(o_s[846:860,532:552].reshape(-1,3),0)*.93*sc); o_=(o_*(1-dk)+np.float32([16,12,24])*dk).astype(np.uint8); o_s=cv2.resize(o_,(768,1344),interpolation=cv2.INTER_AREA); e=fill(o_,o_s,d(m['hd'],33)&(np.indices(man.shape)[0]<640),7)
        s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        Y,X=np.indices(man.shape); desk=(Y>902+0*X).astype(np.uint8); s.desk=Piece(rgba(e,desk,.5),k,step=60)
        ra=(sm(d(z2['bd'],7),3)&pg([(531,610),(560,630),(768,600),(768,960),(531,960)])&(1-pg([(500,600),(533,600),(533,858),(500,858)])))|d(m['ra'],3)|d(m['pen'],3)|pen; ra&=(1-(m['tie']|pg([(500,600),(531,600),(531,858),(500,858)])))|m['pen']|pen
        hd=(sm(d(z2['bd'],7),3)&d(m['hd'],17)&(1-d(m['ph'],3))&(1-pg([(330,642),(395,652),(445,640),(480,612),(520,590),(520,720),(300,720)])))|d(m['hd']&(Y<560)&(X>300),3)
        body=d(m['bd'],5)&(1-d(m['hd'],1))&(Y>600); body[:,:180]=0; hole=(d(ra,7)|d(m['ph']|m['la'],5)|d(m['cord'],5)*0)&(X>0).astype(np.uint8)
        # what the arms and the head hide of his shirt
        neck=pg([(350,560),(478,560),(478,600),(462,632),(400,662),(362,640)]); tor=0*man
        keep=body&(1-hole); src=sm_.copy(); q=(tor&(1-keep)).astype(np.uint8); s_body=o_
        s.tor=Piece(rgba(s_body,sm(tor|neck|pg([(262,652),(340,618),(400,664),(486,606),(585,652),(612,700),(560,760),(560,905),(292,905),(284,760),(236,700)])),.6),k,step=12,skin=lambda p:np.stack([np.clip((p[:,1]-660)/230,0,1),1-np.clip((p[:,1]-660)/230,0,1)],1).astype(np.float32))
        s.la=Piece(rgba(im,d(m['la'],3)&(1-m['ph']),.6),k,step=9,skin=lambda p:np.stack([np.clip((p[:,1]-740)/130,0,1),1-np.clip((p[:,1]-740)/130,0,1)],1).astype(np.float32))
        mp=((cv2.cvtColor(sm_,cv2.COLOR_BGR2GRAY)<105)&(pg([(278,628),(300,612),(352,612),(376,650),(370,684),(330,692),(300,672),(280,650)])>0)).astype(np.uint8); mp=cv2.morphologyEx(mp,cv2.MORPH_CLOSE,el(9)); s.ph=Piece(rgba(im,d(m['ph'],3)|d(mp,3),.6),k,step=9); s.cord=Piece(rgba(im,d(m['cord'],1)&(1-d(m['sus'],1))&(Y>690),.5),k,step=6,skin=lambda p:np.stack([np.clip((p[:,1]-700)/200,0,1),1-np.clip((p[:,1]-700)/200,0,1)],1).astype(np.float32))
        s.hd=Piece(rgba(im,sm(hd,1.2),.6),k,step=10)
        ml=(X-396)**2*.004*0+580; jaw=(m['hd']&(Y>581)&(X>330)&(X<470)).astype(np.uint8); s.jaw=Piece(rgba(im,sm(jaw,.8),.6),k,step=6,skin=lambda p:np.stack([1-np.clip(1.15-np.abs(p[:,0]-396)/66,0,1),np.clip(1.15-np.abs(p[:,0]-396)/66,0,1)],1).astype(np.float32))
        s.S,s.E,s.H=(612,690),(696,884),(560,886)
        s.ra=Piece(rgba(im,sm(ra,1.0),.6),k,step=9,skin=s.arm); s.old=(im,ra)
        s.pen=Piece(rgba(im,sm(d(m['pen'],3)|pen,.6),.6),k,step=8); s.w2=None
        if os.path.exists('gen/a_owatch_1_big.png') and os.path.exists('mk_ow.npz'):
            zz=np.load('mk_ow.npz'); q=zz['arm']&(1-(pg([(520,680),(552,690),(582,790),(602,846),(596,866),(560,876),(540,862),(520,862)])&(1-cv2.dilate(zz['fist'],el(5))))); s.w2=Piece(rgba(load('gen/a_owatch_1_big.png'),sm(q,1.0),.6),k,step=8,skin=s.lift)
        hsv=cv2.cvtColor(sm_.astype(np.float32)/255,cv2.COLOR_BGR2HSV); s.win=cv2.GaussianBlur(((hsv[...,0]>195)&(hsv[...,0]<235)&(hsv[...,1]>.25)&(hsv[...,2]>.16)&(man==0)).astype(np.float32),(0,0),.8)*np.maximum(poly([[(70,60),(200,90),(205,510),(70,490)]],1),poly([[(685,90),(768,80),(768,560),(685,560)]],1))
        s.tm=S_(1.4,1.0,(-1,6.95),(3.2,7.0),(3.40,7.05),(4.45,8.9),(6,9.0)); s.dr=np.random.default_rng(3).random((90,4))
        s.q=dict(turn=S_(1.5,.8,(-1.5,-3),(.1,-3),(.5,3),(1.4,2),(1.7,8),(OUT,8),(3.0,1),(4.28,0),(4.55,-3),(6,-3)),nod=S_(1.9,.62,(-1.5,4),(.15,4),(.3,9),(.5,3),(.9,3),(1.05,9),(1.25,3),(1.5,4),(1.8,15),(OUT,14),(3.0,5),(4.28,6),(4.55,-9),(6,-10)),tilt=S_(1.3,.75,(-1.5,1.5),(.1,1.5),(.6,-1.6),(1.4,-1),(1.75,3.4),(OUT,3),(3.05,-1.5),(4.3,-1),(4.6,2.5),(6,2)),
          lean=S_(1.2,.8,(-1.5,0),(1.45,0),(1.85,5),(OUT,5),(3.0,0),(4.3,1),(4.6,-3),(6,-3)),up=S_(2.4,.72,(-1.5,0),(UP,0),(UP+.18,1),(OUT+.03,1),(OUT+.24,0),(6,0)),tie=S_(2.2,.25,(-1.5,0),(1.5,0),(1.6,4),(1.9,0),(OUT,0),(2.85,-4),(3.1,0),(6,0)))
        # his pen writes: letters as loops along the line, a lift between words
        n=int(9*FPS); s.pn=np.zeros((n,3),np.float32); x=0.0; ph=0.0
        for i in range(n):
            t=i/FPS-1.5; v=(1.0 if t<UP else 0.0 if t<3.02 else 2.3 if t<4.28 else 0.0)*(ss(3.02,3.2,t) if t>3.0 else 1-ss(UP-.05,UP+.05,t)); ph+=v*2*math.pi*3.1/FPS; x=(x+v*30/FPS); u=x%46; back=ss(40,46,u); s.pn[i]=(26-(u if u<40 else 40*(1-back))*1.0+2.6*math.sin(ph),1.9*math.sin(ph*1.0+1.2)+1.4*math.sin(ph*.5)*min(1,v)-6*math.sin(math.pi*back)*(u>=40),v)
    def lift(s,p):
        u=np.clip((690-p[:,0])/80,0,1)*np.clip((p[:,1]-(835-.25*(640-p[:,0])))/46,0,1); u=np.maximum(u*u*(3-2*u),(p[:,0]<545)*(p[:,1]>845)*1.0); return np.stack([1-u,u],1).astype(np.float32)
    def arm(s,p):
        d=np.clip((p[:,1]-700)/150,0,1); x=np.clip((680-p[:,0])/110,0,1)*np.clip((p[:,1]-820)/40,0,1); w=np.maximum(x,np.clip((p[:,0]<560)*1.0,0,1)); a=1-d; b=d*(1-w); c=d*w; return np.stack([a,b,c],1).astype(np.float32)
    def frame(s,t,cam=None):
        a=lambda n:val(s.q[n],t); br=math.sin(t*1.9); u=ss(-.4,3.2,t); v=ss(3.18,3.6,t); cx,cy,w=372+16*u,655-65*u,700-150*u
        cam=camera(cx,cy,w) if t<3.30 else camera(400-4*ss(3.3,5,t),520-6*ss(3.3,5,t),570-14*ss(3.3,4.8,t)) 
        A,sf,c=canvas(); s.bg.put(c,[I23],cam)
        lean=a('lean'); B=mul(T_(0,-1.3*br),rot(.35*lean,(400,905))); B[1,2]+=lean*.9
        N=(400,625); j=talk(3,t); j=max(0,j) if 1.7<t<2.8 else 0; nod,turn,tilt=a('nod'),a('turn'),a('tilt')
        Hd=mul(B,mul(T_(turn*.75,nod*.75),rot(tilt,N)))
        s.tor.put(c,[T_(0,0),B],cam); s.desk.put(c,[I23],cam)
        s.la.put(c,[I23,mul(T_(turn*.6-.5*tilt,nod*.55),rot(tilt*.5,(170,880)))],cam)
        s.hd.put(c,[Hd],cam)
        if j>.03:                                                              # lips open, the beard goes with the jaw
            q=[cam@np.array([*at(Hd,(396+x*17,580+y*(9.5*j+1.5)+3*j)),1]) for x,y in[(math.cos(b),math.sin(b)) for b in np.linspace(0,2*math.pi,24)]]; p=skia.Path(); p.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); s.jaw.put(c,[Hd,mul(Hd,T_(0,11*j))],cam); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.Color(34,12,12)))
            q=[cam@np.array([*at(Hd,(396+x,580+y+1)),1]) for x,y in((-11,0),(11,0),(9,2.2*min(1,2*j)),(-9,2.2*min(1,2*j)))]; p=skia.Path(); p.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.Color(196,186,168)))
        P_=mul(T_(turn*.75-1.0*tilt,nod*.62),rot(tilt*.8,(250,700))); s.cord.put(c,[I23,P_],cam); s.ph.put(c,[P_],cam)
        # the writing arm
        i=min(len(s.pn)-2,max(0,(t+1.5)*FPS)); f=i-int(i); px,py,vv=s.pn[int(i)]*(1-f)+s.pn[int(i)+1]*f; up=a('up'); E=at(rot(0,(0,0)),s.E)
        Hx=(px*.8,py); 
        sh=skia.Path()
        def write(al,lift=0.0):
            U=mul(B,rot(-px*.04,s.S)); L=mul(T_(px*.35,-lift*.35),rot(-px*.03+lift*.05,s.E)); Hh=mul(T_(px,py-lift),rot(-.10*px+lift*.08,(560,886))); q=[cam@np.array([*at(mul(T_(px,py),I23),(x,y)),1]) for x,y in((415,932),(560,936),(690,922),(690,900),(480,905))]; pp=skia.Path(); pp.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); c.drawPath(pp,skia.Paint(AntiAlias=True,Color=skia.Color(20,8,4,int(110*al)),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,9))); s.ra.put(c,[U,L,Hh],cam,al)
        if s.w2 is None or up<.02: write(1,60*max(0,up))
        else:
            if up<.16: write(1,60*up)
            else:
                v=(up-.16)/.84; E2=(676,896); sh=[cam@np.array([*q,1]) for q in((430+30*v,936),(560,938),(690,924),(690,905),(520,912))]; pp=skia.Path(); pp.addPoly([skia.Point(float(x),float(y)) for x,y in sh],True); c.drawPath(pp,skia.Paint(AntiAlias=True,Color=skia.Color(20,8,4,int(110*(1-.75*v))),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,9+14*v)))
                L2=mul(B,mul(T_(-3*v,-9*v-1.0*br*v),rot(37*v+.7*math.sin(t*3)*v,E2))); s.pen.put(c,[mul(L2,T_(px*(1-v),py*(1-v)))],cam); s.w2.put(c,[mul(B,rot(2.5*v,s.S)),L2],cam)
        im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); gx,gy=np.meshgrid(np.arange(0,W,2,dtype=np.float32),np.arange(0,H,2,dtype=np.float32)); X=iv[0,0]*gx+iv[0,2]; Y=iv[1,1]*gy+iv[1,2]
        w=smp(s.win,X,Y); rain=np.zeros_like(X)
        for q in s.dr:
            v_=900+500*q[2]; y=(q[1]*700+v_*t)%700-60
            if not(-60<y<620): continue
            x=(60+q[0]*150) if q[3]<.6 else 680+q[0]*95; c0=cam@np.array([x,y,1]); x0,y0=c0[0]/2,c0[1]/2; 
            if -4<x0<W/2+4 and -30<y0<H/2+30: L_=np.array([[[x0*16,y0*16],[(x0-3)*16,(y0+30)*16]]],np.int32); cv2.line(rain,tuple(int(b) for b in L_[0,0]),tuple(int(b) for b in L_[0,1]),.5,1,cv2.LINE_AA,4)
        lp=1+.02*math.sin(t*7); g=gauss(X,Y,70,590,190,170)*.10*lp; im=im+cv2.resize(w*rain,(W,H))[...,None]*A3(.95,.8,.7)+cv2.resize(g.astype(np.float32),(W,H))[...,None]*A3(.12,.40,.55)*im*2
        # the clock runs
        hv=val(s.tm,t); cx,cy=(cam@np.array([*s.c,1])); q=cam[0,0]
        if cy>-200:
            L=np.zeros((H,W),np.float32)
            for an,ln,th in(((hv%12)/12*2*math.pi,25,3.6),((hv%1)*2*math.pi,38,2.4)):
                cv2.line(L,(int((cx-math.sin(an)*5*q)*16),int((cy+math.cos(an)*5*q)*16)),(int((cx+math.sin(an)*ln*q)*16),int((cy-math.cos(an)*ln*q)*16)),1.0,max(1,int(th*q)),cv2.LINE_AA,4)
            cv2.circle(L,(int(cx*16),int(cy*16)),int(3.6*q*16),1.0,-1,cv2.LINE_AA,4); im=im*(1-L[...,None])+L[...,None]*.03
            if t>3.2: im=im*(1+.45*cv2.resize(gauss(X,Y,*s.c,85).astype(np.float32),(W,H)))[...,None]
        return finish(motes(vig(tone(im.astype(np.float32),.55)),t,7,30),t)
def sheet(e,T,w=330): cv2.imwrite('m.png',np.hstack([cv2.resize(e.frame(t),(w,w*16//9),interpolation=cv2.INTER_AREA) for t in T]))
if __name__=='__main__': sheet(Office(),[float(x) for x in sys.argv[1:]])
