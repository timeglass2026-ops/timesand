import sys; sys.path.insert(0,'/tmp/r/engine')
import cv2
from mese.sharpen import sr
for n in sys.argv[1:]:
    im=cv2.imread(n); o=sr(im); k=3; b=n.rsplit('.',1)[0]+'_big.png'; cv2.imwrite(b,cv2.resize(o,(im.shape[1]*k,im.shape[0]*k),interpolation=cv2.INTER_AREA)); print(n,flush=True)
