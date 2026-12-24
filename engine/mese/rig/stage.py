"""1981, the school play: the curtain opens, she squints into the light, hops, waves at her father, holds the pose; the camera flashes"""
from office import *
class Stage:
    def __init__(s):
        k=s.k=3; O=(200,480); full=load('/tmp/s1/gp/s3_stage_1_big.png'); sm0=load('s3_stage_1.png'); im=full[1440:2340,600:1800].copy(); z=np.load('mk_g.npz'); m={n:sm(z[n],2.5) for n in z.files}; d=lambda q,n=7:cv2.dilate(q,el(n)); Y,X=np.indices(m['hd'].shape)
        def C(p): q=np.zeros((900,1200),np.uint8); cv2.fillPoly(q,[np.array(p,np.int32)],1); return q
        def P(src,mask,step=12,skin=None): return Piece(rgba(src,mask,1.2),3,org=O,step=step,skin=skin)
        s.C=lambda x,y:(O[0]+x/3,O[1]+y/3)
        n='gen/a_sempty_1_big.png'; allm=np.zeros((1344,768),np.uint8); t_=cv2.resize(d(m['girl']|m['boy']|m['lamb'],15),(400,300),interpolation=cv2.INTER_AREA); allm[480:780,200:600]=t_
        e=load(n) if os.path.exists(n) else fill(full,sm0,allm,7); es=cv2.resize(e,(768,1344),interpolation=cv2.INTER_AREA); s.img=full
        mo=sm(np.load('mk_m.npz')['mo'],1); st=np.zeros_like(mo); s.ST=((252,198),(192,404),(511,168),(515,235),(554,264),(495,302),(276,288)); [cv2.circle(st,p,15,1,-1) for p in s.ST]
        e2=fill(e,es,cv2.dilate(st|mo,el(5)),5); s.bg=Piece(np.dstack([e2,np.full(e2.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        s.moon=Piece(rgba(e,cv2.dilate(mo&(1-0*st),el(3)),.6),k,step=12); s.stars=[]
        for x,y in s.ST:
            q=np.zeros((1344,768),np.uint8); cv2.circle(q,(x,y),15,1,-1); hsv=cv2.cvtColor(es,cv2.COLOR_BGR2HSV); star=((hsv[...,2]>120)&(q>0)).astype(np.uint8); s.stars.append(Piece(rgba(e,cv2.dilate(star,el(5)),.5),k,step=8))
        s.heads=[Piece(rgba(full,pg(p),1.2),k,step=14) for p in([(36,925),(40,850),(60,815),(95,808),(130,830),(142,870),(130,920),(110,925)],[(640,870),(645,825),(690,808),(745,815),(768,850),(768,925),(680,920),(650,900)])]
        # the girl
        tie=C([(438,130),(458,130),(460,172),(438,172)])|C([(684,105),(700,105),(700,140),(684,140)]); hd=(d(m['girl'],5)&C([(452,30),(700,30),(700,200),(680,232),(655,262),(600,290),(545,290),(490,262),(462,235),(452,190)])&(1-m['pl'])&(1-m['pr']))|d(m['hd'],5)&(Y<288)|tie
        neck=C([(545,262),(605,262),(612,312),(540,312)]); s.pl=P(im,d(m['pl'],7),8); s.pr=P(im,d(m['pr'],7),8)
        arm=m['al']|m['ar']; tor=d(z['girl'],7)&(Y>283)&(1-d(arm,3))&(1-((Y>638)).astype(np.uint8))&(1-C([(720,120),(900,120),(900,330),(800,360),(712,352),(712,300)]))&(1-C([(300,240),(478,240),(486,300),(470,356),(385,374),(300,374)])); tor|=C([(384,390),(486,356),(560,300),(640,345),(766,382),(684,480),(718,634),(576,566),(442,636),(466,480)])
        b=im.copy(); b[neck>0]=np.median(im[292:300,565:585].reshape(-1,3),0); s.tor=P(b,tor|neck,14)
        s.hd=P(im,sm(hd,2),10); s.al=P(im,d(m['al'],7)|C([(440,330),(500,320),(520,370),(440,378)])&d(m['al'],25),7,lambda p:s.two(p,s.C(395,345),(-1,-.25),14)); s.ar=P(im,d(m['ar'],7),7,lambda p:s.two(p,s.C(752,345),(.55,-.85),12))
        s.ll=P(im,d(m['ll'],7)|C([(508,600),(562,600),(562,660),(508,660)]),12); s.lr=P(im,d(m['lr'],7)|C([(598,600),(652,600),(652,660),(598,660)]),12)
        c=im.copy()
        for x,y in((528,180),(617,177)):
            q=[int(v) for v in np.median(im[214:222,555:590].reshape(-1,3),0)]; cv2.ellipse(c,(x,y),(23,25),0,0,360,q,-1,cv2.LINE_AA); cv2.ellipse(c,(x,y+6),(19,10),0,190,350,(16,14,18),6,cv2.LINE_AA)
        s.shut=P(c,C([(498,146),(650,146),(650,208),(498,208)]),10)
        # the boy and the lamb: feet stay, the rest sways
        sway=lambda y0,y1:(lambda p:np.stack([np.clip((p[:,1]-y0)/(y1-y0),0,1),1-np.clip((p[:,1]-y0)/(y1-y0),0,1)],1).astype(np.float32))
        bn=C([(110,320),(215,320),(215,372),(110,372)]); bb=im.copy(); bb[(bn>0)&(d(m['bh'],3)>0)]=np.median(im[250:270,130:160].reshape(-1,3),0)*.7
        s.boy=P(bb,(d(m['boy'],7)&(1-(d(m['bh'],3)&(Y<352))))|bn&d(m['boy'],1),14,sway(480+430/3,480+640/3)); s.bh=P(im,d(m['bh'],7)&(1-((Y>352)|((X>105)&(X<120)&(Y>340)))),12)
        lb=im.copy(); s.lamb=P(lb,d(m['lamb'],7)&(1-(d(m['lh'],3)&(Y<436)))&(1-d(m['la'],3))&(1-(d(m['la'],15)&(X<968)))|C([(990,420),(1095,420),(1095,470),(990,470)])&d(m['lamb'],1),14,sway(480+540/3,480+690/3)); lear=d(m['lamb'],7)&(Y<438)&(X>925); s.lh=P(im,sm((d(m['lh'],7)|lear)&(1-((Y>444))),2),12); s.la=P(im,d(m['la'],7),7)
        y=np.arange(1344,dtype=np.float32); s.eL=np.interp(y,[150,260,360,450,520,575,600,680,775],[205,196,180,152,112,64,62,78,94]).astype(np.float32); s.eR=np.interp(y,[150,260,360,450,520,575,600,680,775],[563,578,598,632,668,722,722,706,690]).astype(np.float32)
        s.val=1-poly([[(0,0),(768,0),(768,172),(570,172),(510,150),(470,166),(390,172),(300,168),(262,150),(200,172),(0,172)]],1); s.cl=poly([[(0,120),(768,120),(768,776),(0,776)]],.8)*s.val; s.open=S_(.62,.95,(-1.5,.0),(.12,0),(.2,.05),(.35,.03),(1.45,1.0),(6,1.0))
        s.q=dict(cr=S_(2.3,.6,(-1.5,0),(1.38,0),(1.54,1),(1.60,-.35),(1.86,-.2),(1.94,.75),(2.1,0),(6,0)),hop=S_(6,1,(-1.5,0),(6,0)),
          ar=S_(1.8,.6,(-1.5,34),(1.05,34),(1.22,-2),(1.42,16),(1.55,30),(1.72,-40),(1.92,-8),(2.1,-17),(3.1,-17),(3.24,0),(6,0)),al=S_(1.7,.6,(-1.5,-38),(1.42,-34),(1.55,-44),(1.74,40),(1.95,8),(2.2,-28),(3.1,-26),(3.24,0),(6,0)),wv=S_(1.6,.9,(-1.5,0),(2.02,0),(2.2,1),(2.98,1),(3.14,0),(6,0)),
          tilt=S_(1.6,.62,(-1.5,-4),(1.1,-4),(1.3,3),(1.55,0),(2.0,-3),(2.3,6),(2.7,-3),(3.05,5),(3.24,0),(6,0)),nod=S_(1.8,.62,(-1.5,6),(1.12,6),(1.28,2),(1.52,6),(1.72,-5),(1.98,4),(2.2,-1),(3.2,-2),(6,-2)),body=S_(1.4,.7,(-1.5,0),(2.0,0),(2.25,-2.4),(2.65,2),(3.0,-1.6),(3.22,0),(6,0)),
          boy=S_(1.4,.7,(-1.5,1),(1.6,1),(1.9,-1.2),(2.4,3),(2.9,-1),(3.25,1.2),(6,1.2)),bh=S_(1.6,.65,(-1.5,2),(1.2,2),(1.6,8),(2.2,3),(2.7,8),(3.2,0),(6,0)),lamb=S_(1.3,.7,(-1.5,0),(2.2,0),(2.55,-3),(3.0,2),(3.3,0),(6,0)),la=S_(1.6,.7,(-1.5,-24),(2.3,-24),(2.5,0),(3.15,0),(3.3,4),(6,4)))
        # loose hair follows the head: springs driven by the jump
        N=int(9*FPS); s.hair=np.zeros(N); v=0;x=0;py=[s.hopy(i/FPS-1.5) for i in range(N)]
        for i in range(2,N):
            acc=(py[i]-2*py[i-1]+py[i-2])*FPS*FPS; tl=(s.q['tilt'][min(i,len(s.q['tilt'])-1)]-s.q['tilt'][min(i-1,len(s.q['tilt'])-1)])*FPS
            for _ in range(4): v+=(-(2*math.pi*2.1)**2*x-2*.2*2*math.pi*2.1*v+acc*.16)/FPS/4; x+=v/FPS/4
            s.hair[i]=x
    def two(s,p,J,di,soft): di=np.float32(di)/np.hypot(*di); u=np.clip(((p-np.float32(J))@di)/soft*.5+.5,0,1); u=u*u*(3-2*u); return np.stack([1-u,u],1).astype(np.float32)
    def hopy(s,t):
        a,b=1.60,1.90
        return -4*30*((t-a)/(b-a))*(1-(t-a)/(b-a)) if a<t<b else 0.0
    def frame(s,t):
        a=lambda n:val(s.q[n],t); C=s.C; u=ss(-.3,4.6,t); cam=camera(386,655-26*u,690-205*u); A,sf,c=canvas(); s.bg.put(c,[I23],cam)
        s.moon.put(c,[rot(1.7*math.sin(t*1.1),(258,80))],cam)
        for i,(p,q) in enumerate(zip(s.ST,s.stars)): q.put(c,[mul(rot(2.0*math.sin(t*(1.2+.13*i)+i*1.7),(p[0],90)),rot(8*math.sin(t*(1.5+.17*i)+i),p))],cam)
        br=math.sin(t*2.3)
        def shadow(x,y,w,k): 
            X,Y=cam@np.array([*C(x,y),1]); r=w*cam[0,0]/3; c.save(); c.translate(float(X),float(Y)); c.scale(1,.2); c.drawCircle(0,0,float(r),skia.Paint(AntiAlias=True,Color=skia.Color(18,8,3,int(120*k)),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,8))); c.restore()
        # the boy
        shadow(200,795,120,1); B=mul(rot(a('boy'),C(190,790)),T_(0,-.5*br)); s.boy.put(c,[I23,B],cam); s.bh.put(c,[mul(B,rot(a('bh')+.6*br,C(170,350)))],cam)
        shadow(1045,775,100,1); L=mul(rot(a('lamb')+.5*math.sin(t*2.7),C(1045,770)),T_(0,-.6*math.sin(t*2.7+1))); lw=ss(2.35,2.55,t)*(1-ss(3.1,3.25,t)); s.la.put(c,[mul(L,rot(a('la')+20*lw*math.sin((t-2.4)*2*math.pi*2.3),C(985,482)))],cam); s.lamb.put(c,[I23,L],cam); s.lh.put(c,[mul(L,rot(1.3*a('lamb')+1.2*math.sin(t*2.7+.6),C(1040,440)))],cam)
        # the girl: legs fold under her, the hop, the landing
        h=s.hopy(t); cr=a('cr'); dy=9.5*cr; shadow(576,838,130*(1+h/90),1+h/45); hop=T_(0,h)
        for q,hx in((s.ll,535),(s.lr,625)):
            top=C(hx,620)[1]; bot=C(hx,850)[1]; ky=1-dy/(bot-top); q.put(c,[mul(hop,np.array([[1+.10*cr*.5,0,C(hx,0)[0]*(-.10*cr*.5)],[0,ky,bot*(1-ky)]],np.float32))],cam)
        B=mul(hop,mul(T_(0,dy-.55*br),rot(a('body'),C(576,640)))); sq=1-.05*cr; B=mul(B,np.array([[1+.03*cr,0,-C(576,0)[0]*.03*cr],[0,sq,C(0,640)[1]*(1-sq)]],np.float32))
        H_=mul(B,mul(T_(0,a('nod')*.6),rot(a('tilt'),C(576,282)))); i=min(len(s.hair)-2,int((t+1.5)*FPS)); hr=s.hair[i]
        s.pl.put(c,[mul(H_,rot(hr*1.4-.8*a('tilt')+1.5*math.sin(t*2.3),C(446,150)))],cam); s.pr.put(c,[mul(H_,rot(-hr*1.4-.8*a('tilt')+1.5*math.sin(t*2.3+.4),C(694,124)))],cam);
        w=a('wv'); wv=26*w*math.sin((t-2.08)*2*math.pi*2.1); U=mul(B,rot(a('ar')*.75+.15*wv,C(690,340))); s.ar.put(c,[U,mul(U,rot(-a('ar')*.22+wv,C(752,345)))],cam)
        U=mul(B,rot(a('al')*.6,C(495,350))); s.al.put(c,[U,mul(U,rot(a('al')*.5+4*w*math.sin(t*9),C(400,345)))],cam)
        s.tor.put(c,[B],cam); s.hd.put(c,[H_],cam)
        cl=max([float(ss(-.05,0,t-q)*(1-ss(w_,w_+.09,t-q))) for q,w_ in((1.22,.16),(2.62,.04))])
        if cl>.02: s.shut.put(c,[H_],cam,cl)
        s.heads[0].put(c,[rot(1.6*math.sin(t*.9)+3*ss(1.6,1.9,t),(90,950))],cam); s.heads[1].put(c,[rot(1.7*math.sin(t*.8+2)-3*ss(2.2,2.6,t),(705,950))],cam)
        im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); X,Y=np.meshgrid(np.arange(W,dtype=np.float32)*iv[0,0]+iv[0,2],np.arange(H,dtype=np.float32)*iv[1,1]+iv[1,2])
        spot=float(ss(1.15,1.28,t)); fl=.10*math.sin(t*37)*math.exp(-max(0,t-1.2)*7); lx=np.clip(1-np.abs(X-392)/(70+.26*np.clip(Y-130,0,900)),0,1)**.7*(Y>120)*(Y<790); beam=np.clip(gauss(X,Y,385,700,185,120)+lx,0,1)[...,None]; im=im*((.30+.12*beam)*(1-spot)+spot*(.86+.22*beam+fl*beam))
        o=val(s.open,t); iy=np.clip(Y[:,0],0,1343).astype(np.int32); eL,eR=s.eL[iy][:,None],s.eR[iy][:,None]
        if o<.995:
            cm=smp(s.cl,X,Y); wob=6*np.sin(Y*.018+t*4)*(1-o)*min(1,o*8)+3.5*np.sin(Y*.03-t*9)*math.exp(-((t-.24)/.12)**2); L=eL+(386+3-eL)*(1-o)+wob; R=eR+(386-3-eR)*(1-o)-wob
            d=np.maximum(L-X,0); per=np.maximum(eL-6,30); r=d%(2*per); src=eL-np.where(r>per,2*per-r,r); mL=np.clip((L-X)/1.2+.5,0,1)*(X<L+3); d2=np.maximum(X-R,0); per2=np.maximum(768-eR-6,30); r2=d2%(2*per2); src2=eR+np.where(r2>per2,2*per2-r2,r2); mR=np.clip((X-R)/1.2+.5,0,1)
            g=lambda sx:cv2.remap(s.img,(sx*3+1).astype(np.float32),(Y*3+1).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32)/255
            cu=np.where((X<(L+R)/2)[...,None],g(src),g(src2)); m=(np.maximum(mL,mR)*cm)[...,None]; pool=gauss(X,Y,386,470,170,330)[...,None]; im=im*(1-m)+m*cu*(.42+.75*pool)
        im=im+(gauss(X,Y,386,800,420,26)*.10*(.4+.6*spot))[...,None]*A3(.12,.45,.95); fl=float(ss(3.42,3.45,t))*math.exp(-max(0,t-3.45)*9); im=im*(1+.9*fl)+fl*(.75*gauss(X,Y,640,812,46)+.12)[...,None]*A3(1,.97,.92)
        return finish(motes(vig(tone(im.astype(np.float32),.45)),t,7,34),t)
if __name__=='__main__': sheet(Stage(),[float(x) for x in sys.argv[1:]])
