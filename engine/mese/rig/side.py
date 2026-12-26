"""Grandpa from the side: he lifts the photograph to his eyes, leans in, speaks"""
from office import *
import den
from anim.living_still import Wisp
from mese.puppet import Smoke
class Side:
    def __init__(s):
        k=s.k=3; im0=load('/tmp/s1/gp/side_1_big.png'); sm0=load('side_1.png'); z=np.load('mk_s.npz'); m={n:sm(z[n]) for n in z.files}; d=lambda q,n=5:cv2.dilate(q,el(n)); Y,X=np.indices(m['hd'].shape); G=lambda p:pg([(x,y+240) for x,y in p])
        man=(m['man']|m['hd']|m['fr']|m['hnd']|m['arm1']).astype(np.uint8); smoke=pg([(625,215),(720,215),(722,540),(630,560)])
        if os.path.exists('gen/a_sideempty_1_big.png'): e=load('gen/a_sideempty_1_big.png')
        else: e=fill(im0,sm0,d(man|smoke,9),7)
        s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        hand=(m['fr']|m['hnd']|G([(658,520),(700,570),(690,618),(655,585),(630,560)])|G([(524,405),(560,320),(560,420),(545,455),(528,445)])).astype(np.uint8); hand=sm(d(hand,3),1.0)
        armz=G([(492,440),(520,500),(560,545),(640,520),(700,570),(712,640),(600,760),(520,790),(505,700),(500,600)])&(man|m['arm']); arm=sm(armz,1.4)
        hd=d(m['hd'],5); hole=d(hd,5)|d(hand,5)|d(arm,5); body=man&(1-hole)&(1-smoke)|0
        # his body under the arm and behind the beard
        tor=man|G([(230,350),(420,400),(500,440),(526,560),(560,700),(560,790),(640,790),(700,700),(768,660),(768,760),(240,700)]); tor&=1-(((X>528)&(Y<240+600)).astype(np.uint8)); tor&=1-(d(hd,3)&(Y<240+372)); tor=sm(tor,1.6)
        s_=fill(im0,sm0,(tor&(1-(body>0))).astype(np.uint8)&(1-G([(225,350),(300,350),(360,420),(330,460)])),5); s.tor=Piece(rgba(s_,tor,.6),k,step=14,skin=lambda p:np.stack([np.clip((p[:,1]-820)/160,0,1),1-np.clip((p[:,1]-820)/160,0,1)],1).astype(np.float32))
        s.leg=Piece(rgba(im0,sm(m['man'],1.0)&G([(318,800),(345,745),(378,702),(415,685),(445,684),(505,706),(600,756),(700,808),(768,842),(768,960),(318,960)]),.6),k,step=20)
        cap=sm(hd&((Y<240+197)|((X>430)&(Y<240+207)))&(Y<240+215),.8); s.cap=Piece(rgba(im0,cap,.6),k,step=12); s.hd=Piece(rgba(im0,sm(hd,1.2),.6),k,step=10)
        jaw=hd&(Y>240+(322-.10*(X-430)))&(X>300); s.jaw=Piece(rgba(im0,sm(jaw,.7),.6),k,step=6,skin=lambda p:np.stack([1-np.clip((p[:,0]-300)/90,0,1),np.clip((p[:,0]-300)/90,0,1)],1).astype(np.float32))
        s.S,s.E,s.H=(500,700),(606,960),(676,812); s.arm=Piece(rgba(im0,arm,.6),k,step=9,skin=s.sk); s.hand=Piece(rgba(im0,hand,.6),k,step=12)
        s.q=dict(up=S_(1.35,.62,(-1.5,1),(.02,1),(.50,0),(6,0)),fr=S_(1.7,.55,(-1.5,7),(.05,9),(.38,-5),(.75,1),(1.2,-3),(6,-3)),tilt=S_(1.25,.72,(-1.5,9),(.0,9),(.30,8),(.72,-4.5),(1.0,-4),(1.4,6.5),(6,8)),hx=S_(1.1,.8,(-1.5,0),(1.05,0),(1.6,12),(6,14)),lean=S_(.95,.85,(-1.5,.5),(.1,.5),(.6,-.8),(1.05,-.6),(1.6,2.2),(6,2.6)))
        s.w=Wisp(Smoke,lambda t:(716,700),.62,seed=4)
    def sk(s,p):
        ax=np.array(s.E)-np.array(s.H); ax=ax/np.linalg.norm(ax); u=(p-np.array(s.E,np.float32))@np.float32([.42,-.9]); lo=np.clip((u+18)/70,0,1)*np.clip((p[:,0]-545)/40,0,1); lo=lo*lo*(3-2*lo); return np.stack([1-lo,lo],1).astype(np.float32)
    def dens(s,t):
        q=f'/tmp/s1/gp/sm/side2/{max(0,int(round((t+1)*FPS))):04d}.png'; return cv2.imread(q,0)
    def frame(s,t):
        a=lambda n:val(s.q[n],t); br=math.sin(t*1.95); u=ss(-.5,1.9,t); cam=camera(396+18*u,660-58*u,738-88*u); A,sf,c=canvas(); s.bg.put(c,[I23],cam); D=s.dens(t)
        if D is not None:
            im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); X,Y=np.meshgrid(np.arange(W,dtype=np.float32)*iv[0,0]+iv[0,2],np.arange(H,dtype=np.float32)*iv[1,1]+iv[1,2]); im=s.w.lay(im,D,X,Y,t,0.0,.9); A[...,:3]=(np.clip(im,0,1)*255).astype(np.uint8)
        B=mul(rot(a('lean'),(330,1000)),T_(0,-1.7*br)); s.tor.put(c,[I23,B],cam)
        N=(285,640); H_=mul(B,mul(T_(a('hx'),.12*a('hx')),rot(a('tilt'),N))); j=min(1,1.15*talk(0,t)) if t<1.75 else 0
        s.hd.put(c,[H_],cam)
        if j>.03:
            J=mul(H_,rot(5.2*j,(292,505))); q=[cam@np.array([*at(M,p),1]) for M,p in((H_,(446,559)),(H_,(420,563)),(H_,(384,563)),(J,(384,565)),(J,(420,566)),(J,(441,563)))]; p=skia.Path(); p.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.Color(38,14,12))); s.jaw.put(c,[H_,J],cam)
        s.cap.put(c,[mul(H_,rot(-.10*(a('tilt')-val(s.q['tilt'],t-.09)),(300,440)))],cam)
        up=a('up'); S2=at(B,s.S); T=(s.H[0]-34*up+.8*math.sin(t*2.1),s.H[1]+118*up-1.2*br+3*a('lean')); U,L=reach(s.S,s.E,s.H,S2,T); W_=at(L,s.H); s.arm.put(c,[U,L],cam); s.leg.put(c,[I23],cam)
        s.hand.put(c,[rot(a('fr')+10*up+.5*math.sin(t*2.6),s.H,W_)],cam)
        im=A[...,:3].astype(np.float32)/255; return finish(motes(vig(tone(im,1.0)),t,3,34),t)
def smoke():
    os.makedirs('/tmp/s1/gp/sm/side2',exist_ok=True); w=Wisp(Smoke,lambda t:(716,700),.62,seed=4)
    for i,m in enumerate(w.run(230)): cv2.imwrite(f'/tmp/s1/gp/sm/side2/{i:04d}.png',m)
if __name__=='__main__':
    if sys.argv[1]=='smoke': smoke()
    else: sheet(Side(),[float(x) for x in sys.argv[1:]])
