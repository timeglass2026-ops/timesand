# smooths a one-picture light step: gain map (after/before, blurred) faded in before it
import sys,subprocess,numpy as np,cv2,os,shutil
f,k,r=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
c=cv2.VideoCapture(f);fps=c.get(5);F=[]
while 1:
    ok,x=c.read()
    if not ok:break
    F.append(x)
c.release();h,w=F[0].shape[:2];m0=[x.mean() for x in F]
s=(w//4,h//4);b=lambda x:cv2.GaussianBlur(cv2.resize(x,s,interpolation=cv2.INTER_AREA).astype(np.float32),(0,0),9)+3
g=np.clip(b(F[k])/b(F[k-1]),.7,1.8);G=cv2.resize(g,(w,h))
out=f[:-4]+'_j.mp4'
p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-c:v','libx264','-crf','12','-preset','fast','-vf','scale=out_color_matrix=bt709','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out],stdin=subprocess.PIPE)
m1=[]
for i,x in enumerate(F):
    if i<k:
        t=1 if r==0 else max(0,min(1,(i-(k-1-r))/r)); t=t*t*(3-2*t)
        if t>0:x=np.clip(x*(1+(G-1)*t),0,255).astype(np.uint8)
    m1.append(x.mean());p.stdin.write(x.tobytes())
p.stdin.close();p.wait()
if not os.path.exists(f+'.eredeti'):shutil.copy(f,f+'.eredeti')
os.replace(out,f)
print(os.path.basename(f),len(F),fps,'before',np.round(m0[k-2:k+2],1),'after',np.round(m1[k-2:k+2],1),'maxstep',round(max(abs(np.diff(m1))),2))
