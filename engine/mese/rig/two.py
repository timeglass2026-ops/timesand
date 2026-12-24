"""The two of them: Grandpa's hand closes on the boy's arm and draws him in; the boy rests on him and shuts his eyes"""
from office import *
class Two:
    def __init__(s):
        k=s.k=3; im=load('/tmp/s1/gp/two_1_big.png'); sm0=load('two_1.png'); z=np.load('mk_t.npz'); m={n:sm(z[n]) for n in z.files}; d=lambda q,n=5:cv2.dilate(q,el(n)); Y,X=np.indices(m['hd'].shape)
        bh=sm(d(m['bh'],5),1.0)&(1-pg([(505,690),(520,705),(545,722),(560,712),(600,680),(660,700),(660,760),(490,760)])); neck=pg([(512,680),(585,670),(575,705),(548,726),(522,716)]); bb=sm(d(m['bb'],5),1.0); bb&=1-pg([(638,690),(700,720),(700,770),(664,762),(652,735),(640,712)]); hn=sm(d(m['hn'],5),1.0); sl=pg([(628,690),(660,700),(690,730),(692,752),(650,760),(640,720)])&(1-hn)
        n='gen/a_twoempty_1_big.png'; e=load(n) if os.path.exists(n) else fill(im,sm0,d(bh|bb|hn|sl,9),7); es=cv2.resize(e,(768,1344),interpolation=cv2.INTER_AREA)
        e2=fill(e,es,d(sm(hn|sl),11),7) if os.path.exists(n) else e; es=cv2.resize(e2,(768,1344),interpolation=cv2.INTER_AREA)
        hd=m['hd']&(1-pg([(130,440),(143,470),(150,494),(182,500),(200,540),(130,540)])); hd=sm(d(hd,5),1.6)
        man=pg([(82,770),(140,640),(170,618),(250,570),(260,545),(370,555),(440,560),(470,640),(470,860),(400,850),(330,850),(240,860),(230,820),(90,810)]); coat=sm(man,1.5)
        b=fill(e2,es,d(hd,5)&(Y>556),5); b=np.where(cv2.resize(pg([(248,540),(345,540),(330,600),(262,590)])&(1-0*man),(2304,4032),interpolation=0)[...,None]>0,np.array([26,30,38],np.uint8),b).astype(np.uint8) if False else b
        bgx=fill(e2,es,d(hd,7),7); s.bg=Piece(np.dstack([bgx,np.full(bgx.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        s.tor=Piece(rgba(b,(coat&(1-(d(hd,3)&(Y<560)))).astype(np.uint8),.8),k,step=12,skin=lambda p:np.stack([np.clip((p[:,1]-720)/110,0,1),1-np.clip((p[:,1]-720)/110,0,1)],1).astype(np.float32))
        s.hd=Piece(rgba(im,hd,.6),k,step=9); jaw=hd&(Y>519-.20*(X-322))&(X>232)&(X<372); s.jaw=Piece(rgba(im,sm(jaw,.7),.6),k,step=6,skin=lambda p:np.stack([1-np.clip((p[:,0]-236)/60,0,1),np.clip((p[:,0]-236)/60,0,1)],1).astype(np.float32))
        bi=fill(im,sm0,neck&0,3); skin=np.median(sm0[640:652,500:530].reshape(-1,3),0); nb=np.where(cv2.resize(neck,(2304,4032),interpolation=0)[...,None]>0,(skin*.78).astype(np.uint8),im).astype(np.uint8)
        s.bb=Piece(rgba(nb,(bb|neck).astype(np.uint8),.6),k,step=10,skin=lambda p:np.stack([np.clip((p[:,1]-800)/130,0,1),1-np.clip((p[:,1]-800)/130,0,1)],1).astype(np.float32)); s.bh=Piece(rgba(im,bh,.6),k,step=9)
        # eyes shut, happy arcs
        c=im.copy(); 
        for (x,y,rx,ry) in ((473,587,11,21),(514,592,15,23)):
            q=[int(v) for v in np.median(sm0[y+26:y+30,x-4:x+4].reshape(-1,3),0)]; cv2.ellipse(c,(x*k,y*k),(rx*k,ry*k),0,0,360,q,-1,cv2.LINE_AA); cv2.ellipse(c,(x*k,(y+7)*k),(int(rx*.95*k),int(10*k)),0,190,350,(16,14,18),9,cv2.LINE_AA)
        s.shut=Piece(rgba(c,sm(bh&pg([(450,560),(545,560),(545,622),(450,622)]),.8),.6),k,step=9); s.hn=Piece(rgba(im,hn,.6),k,step=8); s.sl=Piece(rgba(im,sm(d(sl|hn,5),1),.6),k,step=8)
        s.foot=Piece(rgba(im,d(m['foot'],5),.6),k,step=14)
        s.q=dict(nod=S_(1.7,.7,(-1.5,-2),(1.95,-2),(2.3,5),(2.75,1),(3.05,6),(3.5,3),(3.75,3),(4.05,-3),(4.5,5),(6,5)),turn=S_(1.2,.8,(-1.5,-4),(1.95,-4),(2.35,7),(6,8)),tilt=S_(1.1,.78,(-1.5,-2.5),(1.95,-2.5),(2.45,5),(3.4,7),(6,8)),lean=S_(1.0,.8,(-1.5,0),(2.0,0),(2.5,1.6),(6,2.2)),sh=S_(1.1,.8,(-1.5,0),(3.55,0),(3.95,-5),(4.55,4),(6,3)),
          h=S_(2.2,.62,(-1.5,0),(1.92,0),(2.06,1),(2.12,1),(2.26,0),(6,0)),grip=S_(2.0,.7,(-1.5,0),(2.08,0),(2.26,1),(6,1)),pat=S_(2.6,.6,(-1.5,0),(3.0,0),(3.09,1),(3.2,0),(3.32,1),(3.44,0),(6,0)),
          boy=S_(1.25,.72,(-1.5,1.5),(2.10,1.5),(2.55,-8.5),(3.3,-9.5),(6,-10)),bhd=S_(1.3,.66,(-1.5,2),(1.95,2),(2.15,4),(2.65,-5),(3.2,-9),(3.75,-13),(6,-14)))
        s.bl=(2.02,)
    def frame(s,t):
        a=lambda n:val(s.q[n],t); br=math.sin(t*1.95); u=ss(1.5,5.4,t); cam=camera(392+4*u,684-32*u,738-148*u); A,sf,c=canvas(); s.bg.put(c,[I23],cam)
        ft=2.2*max(0,math.sin(t*2.7))*(1-ss(3.4,3.9,t)); s.foot.put(c,[rot(-ft,(385,1290))],cam)
        B=mul(rot(a('lean'),(330,860)),T_(0,-1.4*br+a('sh'))); s.tor.put(c,[I23,B],cam); H_=mul(B,mul(T_(a('turn')*.8,a('nod')*.7),rot(a('tilt'),(285,575)))); j=min(1,1.2*talk(8,t)) if t>2.2 else 0
        s.hd.put(c,[H_],cam)
        if j>.03:
            r=lambda x:-.22*x; q=[cam@np.array([*at(H_,(322+x*13,519+y*(6.5*j+1.0)+2.4*j+r(x*13))),1]) for x,y in[(math.cos(b),math.sin(b)) for b in np.linspace(0,2*math.pi,24)]]; p=skia.Path(); p.addPoly([skia.Point(float(x),float(y)) for x,y in q],True); s.jaw.put(c,[H_,mul(H_,rot(4.6*j,(210,500)))],cam); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.Color(38,14,12)))
        g,h=a('grip'),a('h'); BB=mul(rot(a('boy'),(560,950)),T_(0,-1.0*math.sin(t*2.6+1))); G=mul(T_(12*h-16*g,-9*h-10*g+a('pat')*-5),rot(9*h-6*g+a('pat')*7,(690,745)))
        G=mul(G,I23); follow=mul(rot(a('boy')*.55*g,(560,950)),I23); GM=mul(follow,G)
        s.sl.put(c,[GM],cam); s.bb.put(c,[I23,BB],cam); BH=mul(BB,mul(T_(0,0),rot(a('bhd')+.5*math.sin(t*1.7),(548,712)))); s.bh.put(c,[BH],cam)
        cl=max(float(ss(-.05,0,t-2.04)*(1-ss(.05,.13,t-2.04))),float(ss(3.52,3.68,t)))
        if cl>.02: s.shut.put(c,[BH],cam,cl)
        s.hn.put(c,[GM],cam)
        return finish(motes(vig(tone(A[...,:3].astype(np.float32)/255,.85)),t,3,34),t)
if __name__=='__main__': sheet(Two(),[float(x) for x in sys.argv[1:]])
