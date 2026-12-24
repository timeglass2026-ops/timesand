"""Cut-out animation: drawn pieces (RGBA) on a skeleton. Each piece is a fine mesh; every mesh point follows its bones, so sleeves
bend at the elbow and hair swings. Two-bone reach for hands, springs for everything loose."""
import math,cv2,numpy as np,skia
W,H=1080,1920
def ss(a,b,x):
    u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def rgba(img,mask,soft=.8,k=1):
    """img BGR big, mask small -> premultiplied BGRA of the big size"""
    h,w=img.shape[:2]; m=cv2.resize(mask.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); m=np.clip((cv2.GaussianBlur(m,(0,0),soft*w/mask.shape[1])-.5)*2.2+.5,0,1)
    return np.dstack([(img*m[...,None]).astype(np.uint8),(m*255).astype(np.uint8)])
class Piece:
    """tex: premultiplied BGRA at scale k of still pixels; org: still position of its top-left; bones: [(name, joint, polyline axis, reach)]"""
    def __init__(s,tex,k,org=(0,0),step=14,skin=None,crop=True):
        if crop:
            ys,xs=np.where(tex[...,3]>3); y0,y1,x0,x1=max(0,ys.min()-4),ys.max()+5,max(0,xs.min()-4),xs.max()+5; tex=tex[y0:y1,x0:x1]; org=(org[0]+x0/k,org[1]+y0/k)
        s.tex=np.ascontiguousarray(tex); s.k=k; h,w=tex.shape[:2]; st=max(4,int(step*k)); gx=np.append(np.arange(0,w-1,st),w-1); gy=np.append(np.arange(0,h-1,st),h-1); nx,ny=len(gx),len(gy)
        X,Y=np.meshgrid(gx,gy); s.uv=np.stack([X.ravel(),Y.ravel()],1).astype(np.float32); s.p=s.uv/k+np.array(org,np.float32)
        a=tex[...,3]; I=[]
        for j in range(ny-1):
            for i in range(nx-1):
                if a[gy[j]:gy[j+1]+1,gx[i]:gx[i+1]+1].max()>2: q=j*nx+i; I+=[q,q+1,q+nx,q+1,q+nx+1,q+nx]
        s.I=I; s.uvp=[skia.Point(float(u),float(v)) for u,v in s.uv]
        s.shader=skia.Image.fromarray(s.tex,colorType=skia.kBGRA_8888_ColorType,alphaType=skia.kPremul_AlphaType,copy=True).withDefaultMipmaps().makeShader(skia.TileMode.kClamp,skia.TileMode.kClamp,skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)) if hasattr(skia.Image,'withDefaultMipmaps') else skia.Image.fromarray(s.tex,colorType=skia.kBGRA_8888_ColorType,alphaType=skia.kPremul_AlphaType,copy=True).makeShader(skia.TileMode.kClamp,skia.TileMode.kClamp,skia.SamplingOptions(skia.FilterMode.kLinear))
        s.col=[0xFFFFFFFF]*len(s.p)
        s.w=skin(s.p) if skin else np.ones((len(s.p),1),np.float32)
    def put(s,cv,Ms,cam,alpha=1.0,tint=None):
        """Ms: one 2x3 per weight column (still -> still); cam: 2x3 still -> screen"""
        P=np.c_[s.p,np.ones(len(s.p),np.float32)]; q=sum(s.w[:,i:i+1]*(P@np.asarray(M,np.float32).T) for i,M in enumerate(Ms)); q=np.c_[q,np.ones(len(q))]@cam.T
        v=skia.Vertices(skia.Vertices.VertexMode.kTriangles_VertexMode,[skia.Point(float(a),float(b)) for a,b in q],s.uvp,s.col,s.I)
        pt=skia.Paint(Shader=s.shader,AntiAlias=True); pt.setAlphaf(alpha)
        if tint: pt.setColorFilter(skia.ColorFilters.Matrix(tint))
        cv.drawVertices(v,pt)
I23=np.array([[1,0,0],[0,1,0]],np.float32)
def rot(a,c,to=None,s=1.0):
    """turn by a degrees about c, then carry c to `to`"""
    r=math.radians(a); co,si=math.cos(r)*s,math.sin(r)*s; to=c if to is None else to; return np.array([[co,-si,to[0]-co*c[0]+si*c[1]],[si,co,to[1]-si*c[0]-co*c[1]]],np.float32)
def mul(A,B): a=np.vstack([A,[0,0,1]]); b=np.vstack([B,[0,0,1]]); return (a@b)[:2].astype(np.float32)
def at(M,p): return (float(M[0][0]*p[0]+M[0][1]*p[1]+M[0][2]),float(M[1][0]*p[0]+M[1][1]*p[1]+M[1][2]))
def along(a,b,soft):
    """weight 0 before joint, 1 after: across the line that halves the bend at b coming from a"""
    a,b=np.float32(a),np.float32(b); d=(b-a)/np.linalg.norm(b-a)
    def f(p): u=np.clip(((p-b)@d)/soft*.5+.5,0,1); u=u*u*(3-2*u); return np.stack([1-u,u],1).astype(np.float32)
    return f
def reach(S,E,Hn,S2,T,bend=None,grow=1.12):
    """arm drawn with shoulder S, elbow E, wrist Hn; shoulder now S2, wrist wanted at T -> (upper matrix, lower matrix)"""
    S,E,Hn,S2,T=[np.float64(v) for v in(S,E,Hn,S2,T)]; l1,l2=np.linalg.norm(E-S),np.linalg.norm(Hn-E); d=np.linalg.norm(T-S2); g=min(grow,max(1,d/(l1+l2-1e-3))); l1,l2=l1*g,l2*g; d=min(d,l1+l2-1e-3); d=max(d,abs(l1-l2)+1e-3)
    if bend is None: a_,b_=E-S,Hn-E; c=a_[0]*b_[1]-a_[1]*b_[0]; bend=1 if c>0 else -1
    base=math.atan2(*(T-S2)[::-1]); a=math.acos(np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1)); th=base-bend*a; E2=S2+l1*np.array([math.cos(th),math.sin(th)]); th2=math.atan2(*(T-E2)[::-1])
    r1=math.degrees(th-math.atan2(*(E-S)[::-1])); r2=math.degrees(th2-math.atan2(*(Hn-E)[::-1])); return rot(r1,S,S2,g),rot(r2,E,E2,g)
def camera(cx,cy,w,roll=0):
    s=W/w; r=math.radians(-roll); c,q=math.cos(r)*s,math.sin(r)*s; return np.array([[c,-q,W/2-c*cx+q*cy],[q,c,H/2-q*cx-c*cy]],np.float64)
def canvas(bg=(0,0,0)):
    a=np.zeros((H,W,4),np.uint8); a[...,:3]=bg; a[...,3]=255; sf=skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W,H,skia.kBGRA_8888_ColorType,skia.kPremul_AlphaType),a,W*4); return a,sf,sf.getCanvas()
