"""Over the boy's shoulder: he takes the cigar from his lips, talks to the boy, the boy leans in and nods"""
from office import *
from side import Side
import den
from anim.living_still import Wisp
from mese.puppet import Smoke
class Over:
    def __init__(s):
        k=s.k=3; z=np.load('mk_v.npz'); m={n:sm(z[n]) for n in z.files}; d=lambda q,n=5:cv2.dilate(q,el(n)); Y,X=np.indices(m['hd'].shape); q3=[(420,60),(740,60),(740,250),(655,330),(655,500),(540,505),(500,462),(480,380),(430,300)]
        im=den.nosmoke(load('/tmp/s1/gp/over_1_big.png'),3,q3,[[(225,425),(235,370),(290,312),(350,292),(420,315),(482,372),(478,398),(462,410),(456,452),(436,470),(405,495),(410,520),(392,545),(360,540),(300,505),(250,470)],[(404,470),(412,460),(492,458),(498,482),(540,520),(585,570),(585,600),(550,628),(500,612),(440,575),(425,565),(400,520)],[(660,330),(768,330),(768,560),(660,560)]]); sm0=cv2.resize(im,(768,1344),interpolation=cv2.INTER_AREA)
        hand=sm(d(m['hn']|m['cg']|m['wt']|pg([(530,630),(585,590),(610,650),(590,700),(520,680)]),4),1.0); boy=d(m['boy'],3)
        n='gen/a_ohand_1_big.png'; clean=load(n) if os.path.exists(n) else fill(im,sm0,d(hand|pg([(480,455),(500,455),(500,490),(480,490)]),7),5); 
        if os.path.exists(n): hz=d(hand|m['cg'],15)|pg([(395,455),(510,455),(520,520),(400,520)]); hz[:456]=0; hz&=1-pg([(200,280),(455,280),(455,452),(392,466),(200,470)]); hz|=pg([(300,468),(364,466),(392,470),(430,462),(470,462),(470,560),(300,560)]); hz=cv2.dilate(hz,el(3)); Mz=cv2.resize(cv2.GaussianBlur(hz.astype(np.float32),(0,0),2),(2304,4032))[...,None]; clean=(im*(1-Mz)+clean*Mz).astype(np.uint8)
        clean=fill(clean,cv2.resize(clean,(768,1344),interpolation=cv2.INTER_AREA),d(m['boy'],21),4)
        csm=cv2.resize(clean,(768,1344),interpolation=cv2.INTER_AREA)
        hd=d(m['hd'],5); hd=sm(hd|((d(z['hd'],3)>0)),1.0); hd|=pg([(395,480),(420,455),(440,462),(432,520),(400,540)]) if os.path.exists(n) else 0*hd
        bod=sm((m['man']&(1-d(m['hd'],1))&(1-hand))|pg([(420,520),(560,600),(600,650),(560,720),(440,720),(400,560)]),1.4)
        e=fill(clean,csm,d(m['hd'],7),7); s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        b=fill(clean,csm,((d(hd,3)>0)&(Y<548)).astype(np.uint8)&(1-pg([(310,560),(400,560),(430,540),(430,640),(310,640)])),5); neck=pg([(300,515),(410,515),(405,548),(360,560),(325,545)])
        b=np.where(cv2.resize(neck,(2304,4032),interpolation=0)[...,None]>0,np.array([28,34,44],np.uint8),b).astype(np.uint8)
        s.tor=Piece(rgba(b,(bod|neck),.6),k,step=12,skin=lambda p:np.stack([np.clip((p[:,1]-690)/70,0,1),1-np.clip((p[:,1]-690)/70,0,1)],1).astype(np.float32))
        s.hd=Piece(rgba(clean,hd,.6),k,step=9); jaw=hd&(Y>483+.0045*(388-X)**2)&(X>300)&(X<470); s.jaw=Piece(rgba(clean,sm(jaw,.7),.6),k,step=6,skin=lambda p:np.stack([1-np.clip(1.2-np.abs(p[:,0]-388)/62,0,1),np.clip(1.2-np.abs(p[:,0]-388)/62,0,1)],1).astype(np.float32))
        s.hand=Piece(rgba(im,hand,.6),k,step=8)
        bh=boy&(Y<1062)&(1-pg([(540,1052),(560,1040),(690,1040),(768,1070),(768,1344),(300,1344),(480,1130)])); s.bb=Piece(rgba(im,boy&(Y>1000),.7),k,step=20,skin=lambda p:np.stack([np.clip((p[:,1]-1040)/240,0,1),1-np.clip((p[:,1]-1040)/240,0,1)],1).astype(np.float32)); s.bh=Piece(rgba(im,bh,.7),k,step=16)
        s.q=dict(h=S_(1.7,.68,(-1.5,0),(.0,0),(.34,1),(1.9,1),(2.3,.35),(3,.2)),w=S_(2.0,.5,(-1.5,0),(.02,0),(.2,-7),(.5,3),(1.0,-3),(1.35,2),(1.9,2),(2.2,-4),(3,-4)),nod=S_(1.8,.65,(-1.5,2),(.05,2),(.3,-4),(.75,5),(1.2,-1),(1.42,-1),(1.62,-7),(2.0,1),(3,1)),turn=S_(1.3,.8,(-1.5,-5),(.05,-5),(.5,8),(1.4,6),(2.1,10),(3,10)),tilt=S_(1.2,.75,(-1.5,-1),(.1,-1),(.55,4),(1.4,2),(1.65,-1.5),(2.2,2.5),(3,2)),
          boy=S_(1.6,.62,(-1.5,1.5),(.5,1.5),(.95,-2.8),(1.55,-2.8),(1.70,-6),(1.9,-2.5),(3,-3)),by=S_(1.9,.6,(-1.5,0),(.5,0),(.85,-6),(1.55,-6),(1.72,8),(1.95,-5),(3,-5)),lean=S_(1.0,.85,(-1.5,0),(.1,0),(.7,1.6),(1.5,1.0),(2.2,2.2),(3,2.2)))
        s.EL=(655,800); s.TP=(488,478); s.w=Wisp(Smoke,s.tip,.62,seed=9); s.dn='over2'
    def mh(s,t):
        a=lambda n:val(s.q[n],t); h=a('h'); return mul(T_(52*h,86*h-1.2*math.sin(t*1.95)),rot(a('w')+5*h,(560,610)))
    def tip(s,t): return at(s.mh(t),s.TP)
    def smoke(s):
        o=f'/tmp/s1/gp/sm/{s.dn}'; os.makedirs(o,exist_ok=True); w=Wisp(Smoke,lambda x:s.tip(x-1.0),.62,seed=9)
        for i,m in enumerate(w.run(215)): cv2.imwrite(f'{o}/{i:04d}.png',m)
    def lay(s,A,cam,t,warm=1.0,al=.9):
        D=cv2.imread(f'/tmp/s1/gp/sm/{s.dn}/{max(0,int(round((t+1)*FPS))):04d}.png',0)
        if D is None: return
        D=cv2.GaussianBlur(D,(0,0),2.2)
        o=s.w.tip; s.w.tip=lambda x:s.tip(x-1.0); iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); X,Y=np.meshgrid(np.arange(W,dtype=np.float32)*iv[0,0]+iv[0,2],np.arange(H,dtype=np.float32)*iv[1,1]+iv[1,2]); im=s.w.lay(A[...,:3].astype(np.float32)/255,D,X,Y,t+1.0,warm,al); s.w.tip=o; A[...,:3]=(np.clip(im,0,1)*255).astype(np.uint8)
    def frame(s,t):
        a=lambda n:val(s.q[n],t); br=math.sin(t*1.95); u=ss(-.5,2.6,t); cam=camera(392-14*u,650-30*u,690-84*u); A,sf,c=canvas(); s.bg.put(c,[I23],cam); s.lay(A,cam,t)
        B=mul(rot(a('lean')*.7,(330,860)),T_(0,-1.4*br)); s.tor.put(c,[I23,B],cam); H_=mul(B,mul(T_(a('turn')*.8,a('nod')*.7),rot(a('tilt'),(352,560)))); j=min(1,1.2*talk(1,t)) if t<2.3 else 0
        s.hd.put(c,[H_],cam)
        if j>.03:
            q=[cam@np.array([*at(H_,(388+x*19,483.5+y*(6.5*j+1.0)+3.0*j+.0045*(x*19)**2)),1]) for x,y in[(math.cos(b),math.sin(b)) for b in np.linspace(0,2*math.pi,24)]]; p=skia.Path(); p.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); s.jaw.put(c,[H_,mul(H_,T_(.6*j,8.5*j))],cam); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.Color(38,14,12)))
        M=s.mh(t); s.hand.put(c,[M],cam); x,y=at(M,s.TP); X,Y=cam@np.array([x,y,1]); r=46*cam[0,0]; c.drawCircle(float(X),float(Y),r,skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(float(X),float(Y)),r,[skia.Color(255,120,30,int(70+18*math.sin(t*9)+14*math.sin(t*23))),skia.Color(255,90,10,0)]),BlendMode=skia.BlendMode.kPlus))
        lb=.5*math.sin(t*2.3); Bb=mul(T_(-1.2*u*0,a('by')*.45-lb),rot(a('boy')*.45,(640,1330))); cam2=camera(392-26*u,650-22*u,690-104*u); s.bb.put(c,[I23,Bb],cam2); s.bh.put(c,[mul(Bb,mul(T_(0,a('by')*.6),rot(a('boy'),(640,1075))))],cam2)
        return finish(motes(vig(tone(A[...,:3].astype(np.float32)/255)),t,3,34),t)
if __name__=='__main__':
    e=Over()
    if sys.argv[1]=='smoke': e.smoke()
    else: sheet(e,[float(x) for x in sys.argv[1:]])
