"""The car from outside, racing through the rain: wheels turn, nose lifts on the bump, water flies"""
import cv2,numpy as np,math,skia,os
from mesh import *
A3=lambda *c:np.array(c,np.float32)
def ease(a,b,u): u=min(1,max(0,u)); return a+(b-a)*u*u*(3-2*u)
class Ext:
    K=[(1.10,1500.),(1.24,560.),(1.42,470.),(1.75,-1700.)]                      # middle of the car on the screen
    def __init__(s):
        im=cv2.imread('gen/a_xcar_1_big.png'); sm=cv2.imread('gen/a_xcar_1.png'); k=3; q=sm.astype(np.float32); bg=q[10:60,10:60].reshape(-1,3).mean(0); d=np.abs(q-bg).max(2); sat=q.max(2)-q.min(2); m=((d>26)&~((sat<12)&(q.min(2)>120)&(np.indices(d.shape)[0]>540)&(d<70))).astype(np.uint8)
        f=np.zeros((770,1346),np.uint8); g=1-m; cv2.floodFill(g,f,(5,5),2); car=(g!=2).astype(np.uint8); car[612:]=0
        for x0,x1 in((100,212),(384,1000),(1152,1290)): car[566 if x0==384 else 552:,x0:x1]=0
        n,l,st,_=cv2.connectedComponentsWithStats(car); car=(l==1+st[1:,4].argmax()).astype(np.uint8); hp=np.zeros_like(car); cv2.fillPoly(hp,[np.array([(655,250),(752,250),(752,336),(676,336),(690,316),(672,306),(667,285),(670,266)],np.int32)],1); glass=(m==0)&(car>0)&(hp==0)
        s.k=k; s.W=[(296,526,84),(1079,525,80)]; wm=np.zeros_like(car)
        for x,y,r in s.W: cv2.circle(wm,(x,y),r+3,1,-1)
        body=car.copy(); al=np.clip(cv2.resize(cv2.GaussianBlur(body.astype(np.float32),(0,0),.8),(1344*k,768*k)),0,1); al=np.clip((al-.5)*2.4+.5,0,1); gl=cv2.resize(cv2.GaussianBlur(glass.astype(np.float32),(0,0),.8),(1344*k,768*k)); gl=np.clip((gl-.4)*2.4+.4,0,1); al*=1-.86*gl
        wb=cv2.resize(cv2.GaussianBlur(wm.astype(np.float32),(0,0),1),(1344*k,768*k))[...,None]; t=im.astype(np.float32); t=t*(1-gl[...,None]*.9)+A3(40,60,90)*gl[...,None]*.9; t=t*(1-wb)+A3(10,8,9)*wb
        yy=np.linspace(0,768,768*k)[:,None,None]; t*=1.0-.38*np.clip((yy-330)/260,0,1); s.car=Piece(np.dstack([(t*al[...,None]).clip(0,255).astype(np.uint8),(al*255).astype(np.uint8)]),k,step=60)
        s.wh=[]
        for x,y,r in s.W:
            c=np.zeros((768*k,1344*k),np.float32); cv2.circle(c,(int(x*k),int(y*k)),int((r-1)*k),1,-1,cv2.LINE_AA); s.wh.append(Piece(np.dstack([(im*c[...,None]*.85).astype(np.uint8),(c*255).astype(np.uint8)]),k,step=20))
        st=cv2.imread('gen/a_xstreet_1_big.png'); st=cv2.resize(st,(2688,1536),interpolation=cv2.INTER_AREA); s.st=np.hstack([st,cv2.flip(st,1)]); r=np.random.default_rng(3); s.r=r.random((620,6)); s.rn=r.random((130,4))
    def x(s,t):
        K=s.K
        for (a,x0),(b,x1) in zip(K,K[1:]):
            if t<b: 
                u=max(0,(t-a)/(b-a)); return x0+(x1-x0)*(1-(1-u)**2 if a==1.10 else (u if a==1.24 else u*u))
        return K[-1][1]
    def frame(s,t):
        sc=1.18; x=s.x(t); v=(s.x(t+.008)-s.x(t-.008))/.016; vb=2900+max(0,-v)*.0; off=(vb*(t-1.0))%5376
        g=1.5; M=np.float32([[g,0,off*1.0-5376],[0,g,-90]]); bg=cv2.warpAffine(s.st,np.float32([[g,0,off-5376*g+800],[0,g,-384]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); bg=cv2.blur(bg,(75,1)); A,sf,c=canvas(); A[...,:3]=(bg*.88).astype(np.uint8)
        bump=math.exp(-((t-1.34)/.035)**2); Y=1650; jy=2.5*math.sin(t*61)-15*bump; pit=1.1+1.6*math.exp(-((t-1.37)/.05)**2)-1.2*bump; cam=np.array([[sc,0,x-sc*680],[0,sc,Y-sc*606]]); bm=mul(np.float32([[1,0,0],[0,1,jy]]),rot(pit,(1000,520)))
        # its reflection on the wet road
        ref=np.array([[sc,0,x-sc*680],[0,-sc*.62,Y+sc*.62*606+4]]); s.car.put(c,[bm],ref,.26)
        sh=skia.Paint(AntiAlias=True,Color=skia.Color(4,4,8,170),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,14)); c.drawOval(skia.Rect.MakeLTRB(x-sc*590,Y-20,x+sc*600,Y+26),sh)
        s.car.put(c,[bm],cam)
        for i,p in enumerate(s.wh):
            wx,wy,r=s.W[i]; a=-t*1500*(1+.03*i)
            for j,al in enumerate((1.0,.5,.34)): p.put(c,[mul(np.float32([[1,0,0],[0,1,-9*bump*(1-i)]]),rot(a-j*17,(wx,wy)))],cam,al)
        # water thrown up behind both wheels
        white=lambda a:skia.Paint(AntiAlias=True,Color4f=skia.Color4f(.80,.72,.66,a))
        for i,q in enumerate(s.r):
            wx=s.W[i%2][0]; life=.16+.22*q[0]; u=((t*1.0+q[1]*life)%life)/life; d=u*life; X=x+sc*(wx-680)+sc*30+(900+900*q[2])*d; Yy=Y-8-(200+900*q[3]**1.6)*d*(1 if q[5]<.8 else 1.4)+1500*d*d; r=(1.2+4.2*q[4]**2)*(1+1.2*u); 
            if Yy<Y+24: c.drawOval(skia.Rect.MakeLTRB(X-r*2.6,Yy-r*.8,X+r*2.6,Yy+r*.8),white(.62*(1-u)**1.2))
        for i in(0,1):
            X=x+sc*(s.W[i][0]-680); pt=skia.Path(); pt.moveTo(X+20,Y); pt.quadTo(X+190,Y-150-20*math.sin(t*50+i),X+470,Y-60); pt.quadTo(X+300,Y+16,X+20,Y+8); c.drawPath(pt,skia.Paint(AntiAlias=True,Color4f=skia.Color4f(.85,.78,.72,.20),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,12)))
        im=A[...,:3].astype(np.float32)/255; xx=np.arange(0,W,2,dtype=np.float32)[None]; yy=np.arange(0,H,2,dtype=np.float32)[:,None]; hx,hy=x+sc*(120-680),Y+sc*(436-606)+jy*sc                         # the beam runs ahead
        dx=hx-xx; w=16+dx*.20; b=np.where(dx>0,np.exp(-((yy-hy-dx*.07)/np.maximum(w,1))**2)*np.exp(-dx/620)*.75,0)+np.exp(-((xx-hx)**2+(yy-hy)**2)/46**2)*1.1+np.exp(-((xx-hx)**2+(yy-hy)**2)/150**2)*.3
        rn=np.zeros((H//2,W//2),np.float32)
        for q in s.rn:
            y=(q[0]*H+3300*(t+q[2]))%(H+200)-100; X=(q[1]*1900+1700*t)%1900-400; l=70+60*q[3]; cv2.line(rn,(int(X/2),int(y/2)),(int((X-l*.55)/2),int((y-l)/2)),.25+.3*q[3],1,cv2.LINE_AA)
        b=cv2.resize(b.astype(np.float32),(W,H))[...,None]; rn=cv2.resize(rn,(W,H))[...,None]; im=im+b*A3(.42,.80,1.0)+rn*A3(.62,.58,.55)
        X=np.arange(W,dtype=np.float32)[None]; y=np.arange(H,dtype=np.float32)[:,None]; im*=(1-.30*np.clip(((X-W/2)/(W*.75))**2+((y-H*.47)/(H*.68))**2,0,1)**1.3)[...,None]; im=im*A3(.95,1.0,1.10)
        b=cv2.resize(np.clip(im-.55,0,1),(W//4,H//4),interpolation=cv2.INTER_AREA); im+=.4*cv2.resize(cv2.GaussianBlur(b,(0,0),12),(W,H)); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    e=Ext(); T=(1.13,1.22,1.34,1.46,1.6); cv2.imwrite('m.png',np.hstack([cv2.resize(e.frame(t),(400,711),interpolation=cv2.INTER_AREA) for t in T]))
