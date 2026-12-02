import os,sys
from multiprocessing import Pool
from PIL import Image
D=sys.argv[1]
def f(p):
    w=p[:-4]+'.webp'
    Image.open(p).save(w,quality=88,method=6);os.remove(p);return 1
if __name__=='__main__':
    ps=[os.path.join(d,x) for d,_,fs in os.walk(D) for x in fs if x.endswith('.png')]
    with Pool(4) as pool:n=sum(pool.imap_unordered(f,ps,chunksize=16))
    print('converted',n)
