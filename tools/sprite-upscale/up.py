import numpy as np,onnxruntime as ort,sys,os
from PIL import Image,ImageFilter
_s={}
def sess(m):
    if m not in _s:
        o=ort.SessionOptions();o.intra_op_num_threads=int(os.environ.get('TH','4'))
        _s[m]=ort.InferenceSession(os.path.join(os.path.dirname(os.path.abspath(__file__)),m+'.onnx'),o,providers=['CPUExecutionProvider'])
    return _s[m]
def bleed(rgb,a):
    # fill colour under transparent pixels from neighbours
    rgb=rgb.copy();m=(a>8)
    if m.all() or not m.any():return rgb
    acc=rgb*m[...,None];cnt=m.astype(np.float32)
    for _ in range(6):
        sh=[(0,1),(0,-1),(1,0),(-1,0)]
        s=np.zeros_like(acc);c=np.zeros_like(cnt)
        for dy,dx in sh:
            s+=np.roll(np.roll(acc,dy,0),dx,1);c+=np.roll(np.roll(cnt,dy,0),dx,1)
        new=(~m)&(c>0)
        rgb[new]=s[new]/c[new][:,None];acc[new]=rgb[new];cnt[new]=1;m=m|new
    return rgb
def run(model,arr):
    x=arr.transpose(2,0,1)[None].astype(np.float32)
    return np.clip(sess(model).run(None,{'x':x})[0][0].transpose(1,2,0),0,1)
def upscale(im,model='rrdb',scale=2,pad=4):
    im=im.convert('RGBA');a0=np.asarray(im).astype(np.float32)
    a0=np.pad(a0,((pad,pad),(pad,pad),(0,0)))
    rgb=bleed(a0[...,:3],a0[...,3])/255.;al=a0[...,3:]/255.
    o=run(model,rgb);oa=run(model,np.repeat(al,3,2)).mean(2)
    H,W=o.shape[:2];p4=pad*4;o=o[p4:H-p4,p4:W-p4];oa=oa[p4:H-p4,p4:W-p4]
    out=np.dstack([o,oa])*255
    img=Image.fromarray(np.clip(out+.5,0,255).astype(np.uint8),'RGBA')
    if scale!=4:
        w,h=im.size;img=img.resize((w*scale,h*scale),Image.LANCZOS)
    # clean almost-transparent junk
    d=np.asarray(img).copy();d[...,3][d[...,3]<10]=0;return Image.fromarray(d,'RGBA')
if __name__=='__main__':
    for p in sys.argv[2:]:
        upscale(Image.open(p),sys.argv[1]).save(p+'.'+sys.argv[1]+'.png')
def gblur(x,sig):
    r=int(sig*3)+1;k=np.exp(-0.5*(np.arange(-r,r+1)/sig)**2);k/=k.sum()
    x=np.pad(x,((r,r),(r,r))+((0,0),)*(x.ndim-2),mode='edge')
    y=sum(k[i]*x[:,i:i+x.shape[1]-2*r] for i in range(2*r+1))
    return sum(k[i]*y[i:i+y.shape[0]-2*r] for i in range(2*r+1))
def upscale_cm(im,scale=2,pad=4):
    """RRDB edges + colours matched to the original (low-frequency from bicubic)."""
    im=im.convert('RGBA');w,h=im.size
    r=upscale(im,'rrdb',scale,pad)
    b=im.resize((w*scale,h*scale),Image.BICUBIC)
    R=np.asarray(r).astype(np.float32);B=np.asarray(b).astype(np.float32)
    rad=1.2*scale
    aR=gblur(R[...,3],rad);aB=gblur(B[...,3],rad)
    lR=gblur(R[...,:3]*R[...,3:]/255.,rad)/np.maximum(aR,1)[...,None]*255
    lB=gblur(B[...,:3]*B[...,3:]/255.,rad)/np.maximum(aB,1)[...,None]*255
    rgb=R[...,:3]+(lB-lR)
    out=np.dstack([np.clip(rgb,0,255),R[...,3]])
    return Image.fromarray((out+.5).astype(np.uint8),'RGBA')
