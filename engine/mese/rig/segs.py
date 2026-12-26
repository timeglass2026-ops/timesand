import sys; sys.path.insert(0,'/tmp/s1/gp')
import cv2,numpy as np
from samm import Seg
def one(m,k=9):
    b=(m>0).astype(np.uint8); b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((k,k))); n,l,s,_=cv2.connectedComponentsWithStats(b); b=(l==1+s[1:,4].argmax()).astype(np.uint8); c,_=cv2.findContours(b,0,2); z=np.zeros_like(b); cv2.drawContours(z,c,-1,1,-1); return z
def show(im,ms,o,crop=None):
    q=im.copy(); C=[(0,180,0),(200,0,0),(0,0,220),(0,200,200),(200,0,200),(200,200,0)]
    for m,c in zip(ms,C): q[m>0]=q[m>0]//2+np.array(c,np.uint8)//2
    cv2.imwrite(o,q if crop is None else q[crop[1]:crop[3],crop[0]:crop[2]])
