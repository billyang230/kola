import os,sys,time
os.environ['TH']='1'
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from PIL import Image
import numpy as np
SRC,DST=sys.argv[1],sys.argv[2]
def job(rel):
    out=os.path.join(DST,rel)
    if os.path.exists(out):return 0
    from up import upscale_cm
    im=Image.open(os.path.join(SRC,rel)).convert('RGBA');W,H=im.size
    a=np.asarray(im)[...,3]
    ys,xs=np.nonzero(a>0)
    res=Image.new('RGBA',(W*2,H*2),(0,0,0,0))
    if len(xs):
        m=6;x0,y0=max(0,xs.min()-m),max(0,ys.min()-m);x1,y1=min(W,xs.max()+1+m),min(H,ys.max()+1+m)
        res.paste(upscale_cm(im.crop((x0,y0,x1,y1))),(x0*2,y0*2))
    os.makedirs(os.path.dirname(out),exist_ok=True)
    tmp=out+'.tmp.png';res.save(tmp,optimize=True);os.replace(tmp,out);return 1
if __name__=='__main__':
    rels=sorted(os.path.relpath(os.path.join(d,f),SRC) for d,_,fs in os.walk(SRC) for f in fs if f.endswith('.png'))
    t=time.time();n=0
    with Pool(4) as p:
        for i,r in enumerate(p.imap_unordered(job,rels,chunksize=4)):
            n+=r
            if i%200==0:print(i,len(rels),n,round(time.time()-t),flush=True)
    print('DONE',len(rels),round(time.time()-t),flush=True)
