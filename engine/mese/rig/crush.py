"""He drowns the cigar in his whisky: the hand comes down, a hiss, ash and steam"""
from office import *
HIT=1.30
class Crush:
    def __init__(s):
        k=s.k=3; im=load('gen/a_crush_1_big.png'); sm0=load('gen/a_crush_1.png'); z=np.load('mk_x.npz'); d=lambda q,n=5:cv2.dilate(q,el(n)); h,c=sm(z['h']),sm(z['c'])
        tip=pg([(326,905),(426,905),(426,948),(400,958),(350,958),(326,946)]); slv=pg([(590,128),(768,-20),(768,298),(690,345),(660,250)]); H=sm(d(h,7)|d(c,7)|slv|tip|pg([(350,400),(440,400),(430,470),(345,470)]),1.2)
        ash=pg([(268,1010),(300,985),(330,950),(330,915),(428,915),(430,960),(470,985),(490,1025),(440,1052),(330,1055),(280,1040)]); bits=np.zeros_like(h)
        for x,y in((245,720),(279,775),(287,793),(311,758),(268,815),(273,826),(316,815),(298,853),(306,876),(458,863),(446,940),(312,975)): cv2.circle(bits,(x,y),12,1,-1)
        e=fill(im,sm0,d(H&(np.indices(H.shape)[0]<1000)|ash|bits,9),7); dk=np.zeros((1344,768),np.float32); cv2.fillPoly(dk,[np.array([(285,880),(470,880),(480,985),(275,985)],np.int32)],1); dk=cv2.resize(cv2.GaussianBlur(dk,(0,0),10),(2304,4032))[...,None]; e=(e*(1-.8*dk)).astype(np.uint8); e=s.glass(e); s.bg=Piece(np.dstack([e,np.full(e.shape[:2],255,np.uint8)]),k,step=60,crop=False)
        M=cv2.resize(cv2.GaussianBlur(d(ash,7).astype(np.float32),(0,0),4),(2304,4032))[...,None]; s.ash=Piece(np.dstack([(im*M).astype(np.uint8),(M*255).astype(np.uint8)]),k,step=12)
        s.H=Piece(rgba(im,H,.8),k,step=14); s.tip=(376,935)
        rim=pg([(150,1035),(160,900),(592,900),(592,1035)]); g=(im.max(2).astype(np.float32)/255); s.fr=cv2.resize(sm0.astype(np.float32)/255,(768,1344))*cv2.GaussianBlur(rim.astype(np.float32),(0,0),6)[...,None]
        s.y=S_(3.0,.62,(-1.5,-560),(1.02,-560),(HIT,0),(6,0)); s.r=S_(3.2,.55,(-1.5,7),(1.05,7),(HIT,0),(1.38,0),(1.46,-5),(1.56,4.5),(1.66,-2),(6,0)); s.rn=np.random.default_rng(3).random((40,6))
    def glass(s,e):
        q=e.copy(); a=lambda c,ax,a0,a1,col,w:cv2.ellipse(q,(int(c[0]*3),int(c[1]*3)),(int(ax[0]*3),int(ax[1]*3)),0,a0,a1,col,w,cv2.LINE_AA)
        m=np.zeros(q.shape[:2],np.uint8); cv2.ellipse(m,(375*3,1023*3),(210*3,32*3),0,0,360,255,-1); m[:,:258*3]=0; m[:,500*3:]=0; m=cv2.GaussianBlur(m,(0,0),14).astype(np.float32)[...,None]/255*.8; y=np.clip((np.arange(4032)/3-991)/64,0,1)[:,None,None]; q=(q*(1-m)+(np.float32([14,38,104])*(1-y)+np.float32([26,74,178])*y)*m).astype(np.uint8)
        a((375,1023),(210,33),62,118,(60,120,215),6); a((375,1023),(210,33),240,300,(40,80,150),5)
        for p,r_,c_ in(((300,1049),(362,998),(70,98,150)),((362,998),(424,1050),(80,110,165)),((286,990),(306,955),(44,62,96)),((430,962),(458,1000),(44,62,96))): cv2.line(q,tuple(3*v for v in p),tuple(3*v for v in r_),c_,9,cv2.LINE_AA)
        a((375,898),(217,28),252,288,(62,84,140),8); a((375,898),(217,29),70,110,(96,120,178),10); a((375,897),(217,29),72,108,(130,160,215),3)
        return q
    def frame(s,t):
        v=t-HIT; hit=math.exp(-max(0,v)*13)*(v>0); sh=5*hit*math.sin(v*70); u=ss(1.0,2.0,t); cam=camera(384+sh*.4,680+sh,742-74*u); A,sf,c=canvas(); s.bg.put(c,[I23],cam)
        if v>0: s.ash.put(c,[I23],cam,float(ss(0,.05,v)))
        y=val(s.y,t); pr=10*ss(.10,.18,v); M=mul(T_(-.10*y,y),rot(val(s.r,t),(376,985))); 
        c.save(); q=[cam@np.array([*p,1]) for p in((-50,-60),(820,-60),(820,1015),(430,1015-6*0),(376,1000),(322,1015),(-50,1015))]; p=skia.Path(); p.addPoly([skia.Point(float(a),float(b)) for a,b in q],True); c.clipPath(p,skia.ClipOp.kIntersect,True); s.H.put(c,[mul(T_(0,pr),M)],cam); c.restore()
        if v>.03: s.ash.put(c,[I23],cam,float(ss(.03,.08,v)))
        im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]])); X,Y=np.meshgrid(np.arange(0,W,2,dtype=np.float32)*iv[0,0]+iv[0,2],np.arange(0,H,2,dtype=np.float32)*iv[1,1]+iv[1,2])
        # ember on the way down, its light in the glass
        tx,ty=at(mul(T_(0,pr),M),s.tip); em=float(1-ss(-.01,.07,v)); g=np.exp(-((X-tx)**2+(Y-ty)**2)/60**2)*.75*em*(.9+.1*math.sin(t*50))+np.exp(-((X-376)/150)**2-((Y-1040)/70)**2)*.55*hit
        # steam
        st=np.zeros_like(X)
        if v>0:
            for i,q in enumerate(s.rn):
                a=v-.012*i*.6
                if a>0: l=.45+.5*q[3]; k_=max(0,1-a/l); r=16+150*a*(.6+q[4]); st+=np.exp(-((X-(376+(q[0]-.5)*150+(q[1]-.5)*260*a+22*math.sin(a*7+6*q[5])))/r)**2-((Y-(965-(420+420*q[2])*a+260*a*a))/(r*1.25))**2)*.20*k_*min(1,a/.05)
            n=.72+.28*np.sin(X*.045+Y*.03+t*5)*np.sin(Y*.05-X*.02-t*9); st=np.clip(st*n,0,.85)
        G=cv2.resize(np.dstack([g,st]).astype(np.float32),(W,H)); im=im+G[...,:1]*A3(.06,.34,1.0); im=im*(1-G[...,1:]*.8)+G[...,1:]*A3(.42,.55,.72)
        if v>0:                                                                 # drops and ash thrown up
            L=np.zeros((H,W),np.float32); K=cam[0,0]
            for q in s.rn[:26]:
                a=-math.pi*(.14+.72*q[0]); sp=260+420*q[1]; l=.22+.3*q[2]
                if v<l: x=376+(q[3]-.5)*110+math.cos(a)*sp*v; y_=985+math.sin(a)*sp*v+900*v*v; P=cam@np.array([x,y_,1]); cv2.circle(L,(int(P[0]*16),int(P[1]*16)),int((2.2+3*q[4])*K*16),float(1-(v/l)**3),-1,cv2.LINE_AA,4)
            im=im*(1-L[...,None])+L[...,None]*A3(.22,.58,1.0)
        return finish(motes(vig(tone(im.astype(np.float32),1.0)),t,3,34),t)
if __name__=='__main__': sheet(Crush(),[float(x) for x in sys.argv[1:]])
