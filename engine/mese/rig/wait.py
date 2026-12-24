"""The empty seat: her eyes search the hall, find the seat; the hand slides from her brow, the lids close, one tear"""
from office import *
CUT=1.22; FACE=1.80
class Wait:
    def __init__(s):
        k=s.k=3; w=load('/tmp/s1/gp/s3_wait_1_big.png'); ws=load('s3_wait_1.png'); sad=load('/tmp/s1/gp/s7_sad_1_big.png'); z=np.load('mk_w.npz'); m={n:sm(z[n]) for n in z.files}; d=lambda q,n=5:cv2.dilate(q,el(n)); Y,X=np.indices(m['girl'].shape)
        s.has=os.path.exists('gen/a_wdown_1_big.png') and os.path.exists('mk_wd.npz')
        girl=pg([(262,455),(300,440),(330,395),(385,385),(440,395),(470,450),(500,455),(525,500),(520,590),(470,600),(620,620),(620,640),(470,700),(488,785),(460,790),(455,830),(320,830),(315,790),(280,775),(310,690),(262,610),(262,560),(245,555)])
        g_=sm(d(m['girl']|m['arm']|m['st']|m['pl']|m['pr'],5),1.2); leg=pg([(310,770),(370,770),(370,815),(310,815)])|pg([(402,770),(460,770),(460,815),(402,815)])
        if s.has: b=load('gen/a_wdown_1_big.png'); bs=load('gen/a_wdown_1.png'); q=np.load('mk_wd.npz'); D={n:sm(q[n]) for n in q.files}; gd=D['girl']
        else: b=fill(w,ws,d(m['arm'],7),5); bs=cv2.resize(b,(768,1344),interpolation=cv2.INTER_AREA); D={n:m[n] for n in('pl','pr','st')}; D['arm']=0*m['arm']; gd=m['girl']
        allg=d(g_|gd|D['arm']|leg,9)
        n='gen/a_wempty_1_big.png'; e=load(n) if os.path.exists(n) else fill(w,ws,allg&(Y<818),7); 
        if not os.path.exists(n):
            q=e.copy(); a_,b_,c_=252*3,384*3,518*3; q[600*3:820*3,a_:b_]=e[600*3:820*3,2*a_-b_:a_][:,::-1]; q[600*3:820*3,b_:c_]=e[600*3:820*3,c_:2*c_-b_][:,::-1]; v_=np.clip((np.arange(4032)/3-755)/40,0,1)[:,None,None]; e=(e*(1-v_)+q*v_).astype(np.uint8)
        s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        s.front=Piece(rgba(w,(Y>806).astype(np.uint8)&(1-pg([(0,0),(768,0),(768,820),(520,820),(505,812),(100,815),(70,840),(0,840)]))&1,.6),k,step=60)
        torp=pg([(262,570),(330,545),(440,545),(530,600),(530,630),(480,700),(500,790),(270,790),(300,690),(255,605)]); armz=d(D['arm'],3)
        tor=(d(gd|D['st'],5)&torp&(1-pg([(330,540),(440,540),(440,574),(420,583),(350,583),(330,574)]))&(1-(armz&(1-pg([(300,560),(400,560),(400,790),(312,790),(316,700)])))))|pg([(345,560),(425,560),(425,600),(345,600)]); tb=b.copy(); nk=pg([(352,555),(418,555),(418,583),(400,590),(370,590),(352,583)]); tb[cv2.resize(nk,(2304,4032),interpolation=0)>0]=(np.median(bs[545:552,370:400].reshape(-1,3),0)*.80).astype(np.uint8)
        low=(Y>=636).astype(np.uint8); wt=sm(d(m['girl']|m['st'],5)&torp,1.0); tor=(tor&(1-low))|(wt&low); L3=cv2.resize(low,(2304,4032),interpolation=0)[...,None]; tb=np.where(L3>0,w,tb).astype(np.uint8)
        s.tor=Piece(rgba(tb,sm(tor,1.0),.7),k,step=10); s.leg=Piece(rgba(b,leg&d(gd,5),.6),k,step=12)
        # torso with the raised sleeve, while the arm is up
        tw=w.copy(); tw[cv2.resize(nk,(2304,4032),interpolation=0)>0]=(np.median(ws[545:552,370:400].reshape(-1,3),0)*.80).astype(np.uint8); s.torw=Piece(rgba(tw,sm((d(m['girl']|m['st'],5)&torp&(1-pg([(330,540),(440,540),(440,574),(420,583),(350,583),(330,574)]))&(1-pg([(240,500),(306,560),(306,574),(290,600),(255,585)])))|pg([(345,560),(425,560),(425,600),(345,600)]),1.0),.7),k,step=10)
        tie=pg([(298,448),(308,448),(308,470),(298,470)])|pg([(464,455),(473,455),(473,478),(464,478)]); hz=pg([(300,470),(303,430),(330,398),(385,386),(440,400),(466,440),(468,500),(460,540),(425,575),(385,585),(345,575),(312,545),(302,520)]); hd=(sm(d(z['girl'],5),1.2)|(gd>0))&hz; hd|=tie|m['face']&(Y<582)
        s.hd=Piece(rgba(b,sm(hd,1.2),.7),k,step=7,skin=lambda p:(lambda u:np.stack([1-u,u],1).astype(np.float32))(np.clip(1-((p[:,0]-385)/78)**2-((p[:,1]-525)/70)**2,0,1)**.7))
        pz=lambda q:d(q,5)&(1-hz)&(1-tie); s.pl=Piece(rgba(b,sm(pz(D['pl']),.8),.7),k,step=8,skin=lambda p:s.tail(p)); s.pr=Piece(rgba(b,sm(pz(D['pr']),.8),.7),k,step=8,skin=lambda p:s.tail(p))
        s.arm=Piece(rgba(w,sm(d(m['arm'],5)|pg([(262,560),(300,560),(300,600),(270,600)])&d(m['arm'],15),1.0),.7),k,step=8); s.arm3=Piece(rgba(b,sm(d(D['arm3'],3)&(1-pg([(300,560),(470,560),(468,700),(462,760),(476,795),(300,795)])),.8),.7),k,step=8) if s.has else None; s.arm2=Piece(rgba(b,sm(d(D['arm'],5),1.0),.7),k,step=8) if s.has else None
        # eyes: whites, irises, lids
        O=lambda x,y:((1000+x/2)/3,(1480+y/2)/3); s.EL=[O(*p) for p in((25,200),(55,130),(100,92),(150,88),(190,110),(203,160),(180,215),(140,245),(90,245),(50,230))]; s.ER=[O(*p) for p in((413,140),(430,110),(470,85),(520,88),(570,115),(600,160),(590,205),(560,235),(500,245),(440,225),(415,180))]; s.I=((353.9,519.2,10.6),(414.9,518.4,10.2)); s.ir=[]
        for x,y,r in s.I: q=np.zeros((1344,768),np.float32); cv2.circle(q,(int(x*16),int(y*16)),int(r*16),1,-1,cv2.LINE_AA,4); M=np.zeros((4032,2304),np.uint8); cv2.circle(M,(int((x*3+1)*16),int((y*3+1)*16)),int(r*3*16),255,-1,cv2.LINE_AA,4); s.ir.append(Piece(np.dstack([(w*(M[...,None]/255.)).astype(np.uint8),M]),k,step=8))
        R=[O(*p) for p in((390,215),(392,110),(400,56),(430,34),(510,48),(590,78),(632,120),(632,205),(604,214),(568,224),(560,258),(470,258),(400,238))]; G_=np.median(ws[536:550,376:392].reshape(-1,3),0)/np.maximum(np.median(cv2.resize(sad,(768,1344),interpolation=cv2.INTER_AREA)[536:550,376:392].reshape(-1,3),0),1); sg=np.clip(sad*G_,0,255).astype(np.uint8); mid=384.4; M=cv2.warpAffine(sg,np.float32([[-1,0,2*(mid*3+1)],[0,1,0]]),(2304,4032),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        def soft(src,poly_): q=np.zeros((1344,768),np.float32); cv2.fillPoly(q,[(np.array(poly_)*16).astype(np.int32)],1.0,cv2.LINE_AA,4); q=cv2.resize(cv2.GaussianBlur(cv2.erode(q,el(3)),(0,0),1.8),(2304,4032))[...,None]; return np.dstack([(src*q).astype(np.uint8),(q*255).astype(np.uint8)])
        s.lids=[Piece(soft(M,[(2*mid-x,y) for x,y in R]),k,step=8),Piece(soft(sg,R),k,step=8)]
        s.q=dict(turn=S_(1.9,.72,(-1.5,-7),(.0,-7),(.22,-9),(.40,8),(.66,10),(.86,0),(6,0)),ex=S_(3.2,.8,(-1.5,-4),(.0,-4.6),(.24,-4.6),(.34,4.8),(.64,4.8),(.74,0),(6,0)),ey=S_(3.2,.8,(-1.5,-1),(.66,-1),(.76,3.4),(6,3.6)),nod=S_(1.6,.7,(-1.5,-3),(.2,-4),(.7,-3),(.92,4),(1.4,4),(1.9,11),(2.6,14),(6,14)),tilt=S_(1.4,.72,(-1.5,-3),(.22,-4),(.5,4),(.9,0),(1.5,0),(2.0,5),(6,6)),
          body=S_(1.2,.75,(-1.5,-1.4),(.25,-1.6),(.55,1.6),(.95,0),(6,0)),sh=S_(1.4,.7,(-1.5,-1),(.8,-2),(1.0,0),(1.6,0),(1.95,7),(6,8)),arm=S_(1.9,.62,(-1.5,0),(1.46,0),(1.56,-5),(1.92,118),(6,118)),ax=S_(1.8,.8,(-1.5,0),(1.52,0),(1.9,1),(6,1)),sw=S_(1.5,.22,(-1.5,-17),(1.84,-17),(1.86,0),(6,0)),lid=S_(2.6,1.0,(-1.5,0),(.92,0),(1.02,.18),(1.30,.18),(1.52,1),(6,1)))
        N=int(9*FPS); s.hr=np.zeros(N); v=x=0.0; T=s.q['tilt'];U=s.q['turn'];V=s.q['nod']
        for i in range(1,min(N,len(T))):
            f=-(T[i]*1.0+U[i]*.8)
            for _ in range(4): v+=((2*math.pi*2.0)**2*(f-x)-2*.24*2*math.pi*2.0*v)/FPS/4; x+=v/FPS/4
            s.hr[i]=x
    def tail(s,p): u=np.clip((p[:,1]-470)/90,0,1); return np.stack([1-u,u],1).astype(np.float32)
    def frame(s,t):
        a=lambda n:val(s.q[n],t); br=math.sin(t*2.6)+.5*max(0,math.sin(t*8))*ss(1.6,2.0,t); u=ss(-.4,1.4,t); close=t>=CUT; v=ss(CUT-.2,3.4,t)
        cam=camera(384+3*u,672-10*u,738-74*u) if not close else camera(384,556+6*v,432-46*v) if t<FACE else camera(392,505-5*ss(FACE,3.0,t),262-16*ss(FACE,3.0,t)); near=t>=FACE
        A,sf,c=canvas(); s.bg.put(c,[I23],cam); s.leg.put(c,[I23],cam)
        B=mul(T_(0,a('sh')-1.0*br),rot(a('body'),(385,790))); up=a('arm'); s.arm3.put(c,[mul(B,rot(1.2*math.sin(t*2)+a('body')*.8,(470,650)))],cam) if s.has else None; fall=up>70 and s.has; arm2=ss(62,88,up) if s.has else 0
        if s.has and t>1.62 and not near: s.arm2.put(c,[mul(B,rot(a('sw')*-1,(292,612)))],cam,1.0) if up>75 else None
        (s.tor if (s.has and (up>45 or near)) else s.torw if s.has else s.tor).put(c,[B],cam)
        turn,nod=a('turn'),a('nod'); H_=mul(B,mul(T_(turn*.35,nod*.55),rot(a('tilt'),(385,590)))); F=mul(H_,T_(turn*.75,nod*.45)); i=min(len(s.hr)-1,int((t+1.5)*FPS)); h=s.hr[i]+1.2*math.sin(t*2.2)+(5*ss(1.6,2.2,t))*0
        for P,pv,sg in((s.pl,(304,460),1),(s.pr,(468,466),1)): g=(-1 if P is s.pr else 1)*3*ss(1.65,2.2,t); P.put(c,[mul(H_,rot(.5*h+g*.5,pv)),mul(H_,rot(1.25*h+g*1.5,pv))],cam)
        s.hd.put(c,[H_,F],cam)
        # eyes
        def path(pts): p=skia.Path(); p.addPoly([skia.Point(*[float(x) for x in cam@np.array([*at(F,q),1])]) for q in pts],True); return p
        l=a('lid'); bl=max(float(ss(-.05,0,t-q)*(1-ss(.03,.10,t-q))) for q in(.31,)); l=max(l,bl); ex,ey=a('ex'),a('ey')
        for E_,I_,(x,y,r) in zip((s.EL,s.ER),s.ir,s.I):
            c.save(); c.clipPath(path(E_),skia.ClipOp.kIntersect,True); X_,Y_=cam@np.array([*at(F,(x,y)),1]); c.drawCircle(float(X_),float(Y_),float((r+1.6)*cam[0,0]),skia.Paint(AntiAlias=True,Color=skia.Color(240,240,246))); I_.put(c,[mul(F,T_(ex,ey))],cam); c.restore()
        if l>.02:
            top,bot=494,533; yl=top+(bot-top)*min(1,l)
            for L_,E_ in zip(s.lids,(s.EL,s.ER)):
                if l>.93: L_.put(c,[F],cam); continue
                c.save(); c.clipPath(path([(250,460),(520,460),(520,yl),(250,yl)]),skia.ClipOp.kIntersect,True); L_.put(c,[mul(F,T_(0,-(1-l)*0))],cam); c.restore()
                xs=[p[0] for p in E_]; x0,x1=min(xs)-1,max(xs)+1; c.save(); c.clipPath(path([(x+(x-(x0+x1)/2)*.10,y+(y-519)*.10) for x,y in E_]),skia.ClipOp.kIntersect,True); q=skia.Path(); P0=[cam@np.array([*at(F,(x0+(x1-x0)*j/12,yl+3.2*(1-(2*j/12-1)**2)*(2*l-1)-1)),1]) for j in range(13)]; q.addPoly([skia.Point(float(x),float(y)) for x,y in P0],False); c.drawPath(q,skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=float(4.6*cam[0,0]),Color=skia.Color(14,10,10))); c.restore()
        # one tear
        w=float(ss(1.95,2.62,t))
        if t>1.88:
            g=min(1,(t-1.88)/.12); x=425-5.5*w*w+1.2*math.sin(w*5); y=533+37*w; P1=[cam@np.array([*at(F,(423.5+(x-423.5)*j/8,531+(y-531)*j/8)),1]) for j in range(9)]; q=skia.Path(); q.addPoly([skia.Point(float(a_),float(b_)) for a_,b_ in P1],False); K=cam[0,0]
            c.drawPath(q,skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeCap=skia.Paint.kRound_Cap,StrokeWidth=3.2*K,Color=skia.Color(200,222,240,110))); X_,Y_=P1[-1]; r=3.7*K*g; q=skia.Path(); q.moveTo(X_,Y_-2.3*r); q.cubicTo(X_+.35*r,Y_-1.1*r,X_+r,Y_-.5*r,X_+r,Y_+.1*r); q.cubicTo(X_+r,Y_+1.25*r,X_-r,Y_+1.25*r,X_-r,Y_+.1*r); q.cubicTo(X_-r,Y_-.5*r,X_-.35*r,Y_-1.1*r,X_,Y_-2.3*r)
            c.drawPath(q,skia.Paint(AntiAlias=True,Color=skia.Color(222,238,250))); c.drawPath(q,skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=.9*K,Color=skia.Color(28,30,44))); c.drawCircle(X_-.35*r,Y_-.15*r,.28*r,skia.Paint(AntiAlias=True,Color=skia.Color(255,255,255)))
        if near:
            pass                                                                # the hand has gone down, only her face
        elif not(s.has and up>75):
            f=up/118; M=mul(mul(H_,T_(turn*.5,nod*.2)),rot(up,(283,590))) if f<.25 else mul(B,mul(T_(4*f,26*f),rot(up,(283,590)))); s.arm.put(c,[M],cam)
        s.front.put(c,[I23],cam)
        im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); X,Y=np.meshgrid(np.arange(0,W,2,dtype=np.float32)*iv[0,0]+iv[0,2],np.arange(0,H,2,dtype=np.float32)*iv[1,1]+iv[1,2])
        d=np.clip(1-np.abs(X-385)/(105+.27*np.clip(Y,0,800)),0,1)**.8*(Y<815); n=.5+.5*np.sin(X*.02+Y*.011-t*.9)*np.sin(Y*.017+t*.6); im=im+cv2.resize((d*n*.035).astype(np.float32),(W,H))[...,None]*A3(.45,.75,1.0); sg=gauss(X,Y,340,1010,120,80)*.35*float(ss(.7,.95,t)); im=im*(1+cv2.resize(sg.astype(np.float32),(W,H)))[...,None]
        return finish(motes(vig(tone(im.astype(np.float32),.45)),t,7,34),t)
if __name__=='__main__': sheet(Wait(),[float(x) for x in sys.argv[1:]])
