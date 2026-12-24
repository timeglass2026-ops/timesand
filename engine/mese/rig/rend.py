"""python3 rend.py name [procs]: every frame of one camera angle into the plate folder"""
import sys,os; sys.path.insert(0,'/tmp/s1/an'); os.chdir('/tmp/s1/an')
import cv2
from multiprocessing import Pool
D={0:4.10,1:4.32,2:4.10,3:4.75,4:2.58,5:3.22,6:2.42,7:4.95,8:4.73}
C=dict(side=(0,-1,1.50),hand=(0,1.50,2.77),mine=(0,2.77,9),over=(1,-1,2.27),blow=(1,2.27,9),stage=(2,-1,9),office=(3,-1,9),wait=(4,-1,9),late=(6,-1,9),now=(7,-1,2.86),tear=(7,2.86,9),deal=(8,-1,1.12),crush=(8,1.12,1.78),two=(8,1.78,9))
OUT='/tmp/s1/gp/plate2'
def make(n):
    if n in('mine','blow','now','tear','deal'): import front; return front.Front(n,front.KEY[n])
    m=__import__(n); return getattr(m,n.capitalize())()
def init(n): global E; cv2.setNumThreads(1); E=make(n)
def job(a):
    k,i=a; f=f'{OUT}/{k}_{i:04d}.jpg'
    if os.path.exists(f) and os.path.getsize(f)>9000: return
    cv2.imwrite(f,E.frame((i-60)/60),[1,95])
if __name__=='__main__':
    n=sys.argv[1]; p=int(sys.argv[2]) if len(sys.argv)>2 else 3; k,a,b=C[n]; os.makedirs(OUT,exist_ok=True); r=lambda t:int(round(t*60))+60
    J=[(k,i) for i in range(r(a),min(r(b),r(D[k]+1.25)))]
    if 'force' in sys.argv: [os.remove(f) for k_,i in J if os.path.exists(f:=f'{OUT}/{k_}_{i:04d}.jpg')]
    with Pool(p,init,(n,)) as P:
        for _ in P.imap_unordered(job,J,6): pass
    print(n,len(J),flush=True)
