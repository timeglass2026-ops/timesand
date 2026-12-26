"""The photograph in his hand: the thumb strokes the frame, a light slides over the glass"""
from office import *
def soft(im,m):
    M=cv2.resize(cv2.GaussianBlur(m.astype(np.float32),(0,0),3),(im.shape[1],im.shape[0]))[...,None]; b=cv2.resize(cv2.GaussianBlur(cv2.resize(im,(384,672),interpolation=cv2.INTER_AREA),(0,0),11),(im.shape[1],im.shape[0])); return (im*(1-M)+b*M).astype(np.uint8)
class Hand:
    def __init__(s):
        k=s.k=3; im=load('/tmp/s1/gp/hand_1_big.png'); sm0=load('hand_s.png'); z=np.load('mk_h.npz'); m={n:sm(z[n]) for n in z.files}; d=lambda q,n=5:cv2.dilate(q,el(n))
        th=sm(d(pg([(372,1058),(420,1050),(470,1046),(520,1048),(556,1078),(552,1108),(500,1128),(440,1132),(395,1140),(372,1150)]),3),1.5); th=pg([(300,1075),(395,1070),(430,1056),(475,1048),(520,1050),(552,1076),(552,1110),(515,1138),(455,1146),(395,1156),(330,1178),(300,1178)])&(1-d(pg([(300,900),(684,1040),(684,1050),(300,1100)]),1)|m['th']|pg([(395,1062),(475,1046),(530,1052),(552,1078),(552,1110),(460,1140),(395,1150)]))
        F=d(m['fr']|m['f1']|m['f2']|m['pl'],5)|pg([(0,960),(60,960),(170,1190),(20,1290),(0,1290)]); F|=pg([(20,1190),(170,1170),(215,1190),(95,1250),(30,1285)])
        R=pg([(604,470),(690,470),(768,600),(768,905),(640,905),(600,700)]); man=d(F,13)|d(m['r'],9)|R; s.bg=Piece(np.dstack([q:=soft(fill(im,sm0,man|d(th,7),7),man|d(th,7)),np.full(q.shape[:2],255,np.uint8)]),k,step=40,crop=False,skin=lambda p:np.stack([1-np.clip((260-p[:,1])/130,0,1),np.clip((260-p[:,1])/130,0,1)],1).astype(np.float32))
        nt=fill(im,sm0,d(th&(F>0),3),5); s.F=Piece(rgba(nt,sm(F&(1-(th&(np.indices(th.shape)[1]>395)&(np.indices(th.shape)[0]>1085))),1.0),.6),k,step=20)
        q_=cv2.GaussianBlur((R|d(m['r'],3)).astype(np.float32),(0,0),5)*(1-cv2.GaussianBlur(np.pad(np.zeros((1344,768),np.float32),0),(0,0),1)); q_=np.maximum(q_,cv2.GaussianBlur(d(m['r'],3).astype(np.float32),(0,0),.7)); q_=cv2.resize(q_,(2304,4032))[...,None]; s.R=Piece(np.dstack([(im*q_).astype(np.uint8),(q_*255).astype(np.uint8)]),k,step=20)
        s.th=Piece(rgba(im,sm(th,1.0),.6),k,step=6,skin=lambda p:(lambda u:np.stack([1-u,u],1).astype(np.float32))((lambda v:v*v*(3-2*v))(np.clip((p[:,0]-318)/110,0,1))))
        g=np.zeros((1344,768),np.float32); cv2.fillPoly(g,[np.array([(148,440),(540,405),(602,965),(190,1000)],np.int32)],1.0); s.gl=cv2.GaussianBlur(g,(0,0),2)
        s.q=dict(r=S_(1.0,.7,(-1.5,2.4),(1.55,2.4),(2.05,-1.2),(2.75,-2.6)),y=S_(1.2,.7,(-1.5,22),(1.55,22),(1.95,0),(3,-4)),th=S_(1.5,.85,(-1.5,0),(1.72,0),(1.98,-13),(2.18,-13),(2.52,3),(2.66,-6),(3.2,-6)))
    def frame(s,t):
        a=lambda n:val(s.q[n],t); u=ss(1.2,3.0,t); cam=camera(384-4*u,700-14*u,718-96*u,.6*u); A,sf,c=canvas(); s.bg.put(c,[mul(T_(-7*u,-5*u),I23),T_(-7*u,-5*u+2*math.sin(t*1.9)+5*talk(0,t))],cam)
        M=mul(T_(1.2*math.sin(t*1.6),a('y')+1.6*math.sin(t*2.1)),rot(a('r')+.2*math.sin(t*2.3),(300,1344))); s.R.put(c,[M],cam); s.F.put(c,[M],cam); r=a('th'); s.th.put(c,[M,mul(M,mul(T_(-.7*r*.6,0),rot(r,(330,1130))))],cam)
        im=A[...,:3].astype(np.float32)/255; iv=np.linalg.inv(np.vstack([cam,[0,0,1]]))@np.eye(3); iv=np.linalg.inv(np.vstack([M,[0,0,1]]))@iv; X0,Y0=np.meshgrid(np.arange(0,W,2,dtype=np.float32),np.arange(0,H,2,dtype=np.float32)); X=iv[0,0]*X0+iv[0,1]*Y0+iv[0,2]; Y=iv[1,0]*X0+iv[1,1]*Y0+iv[1,2]
        g=smp(s.gl,X,Y); x=X+.45*Y-(300+640*ss(1.62,2.70,t)); L=(np.exp(-(x/46)**2)*.20+np.exp(-((x-95)/13)**2)*.12)*g
        im=tone(im,.75)+cv2.resize(L.astype(np.float32),(W,H))[...,None]*A3(.75,.9,1)
        return finish(motes(vig(im),t,3,34),t)
if __name__=='__main__': sheet(Hand(),[float(x) for x in sys.argv[1:]])
