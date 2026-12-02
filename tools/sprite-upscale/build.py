import onnx,numpy as np
from onnx import helper as H, TensorProto as TP, numpy_helper as NH
from loadpth import load
class G:
    def __init__(s,w):s.w=w;s.nodes=[];s.inits=[];s.n=0
    def t(s,p='t'):s.n+=1;return f'{p}{s.n}'
    def init(s,name,arr):s.inits.append(NH.from_array(arr.astype(np.float32),name));return name
    def conv(s,x,k):
        o=s.t();s.nodes.append(H.make_node('Conv',[x,s.init(k+'.weight',s.w[k+'.weight']),s.init(k+'.bias',s.w[k+'.bias'])],[o],pads=[1,1,1,1]));return o
    def op(s,typ,ins,**kw):
        o=s.t();s.nodes.append(H.make_node(typ,ins,[o],**kw));return o
    def lrelu(s,x):return s.op('LeakyRelu',[x],alpha=0.2)
    def const(s,v):
        n=s.t('c');s.inits.append(NH.from_array(np.array(v,dtype=np.float32),n));return n
    def save(s,out,path):
        g=H.make_graph(s.nodes,'g',[H.make_tensor_value_info('x',TP.FLOAT,[1,3,None,None])],[H.make_tensor_value_info(out,TP.FLOAT,None)],s.inits)
        m=H.make_model(g,opset_imports=[H.make_opsetid('',13)]);m.ir_version=8;onnx.save(m,path)
def compact():
    w=load('animev3.pth')['params'];g=G(w);x='x';h=x;i=0
    while f'body.{i}.weight' in w:
        if w[f'body.{i}.weight'].ndim==4:h=g.conv(h,f'body.{i}')
        else:h=g.op('PRelu',[h,g.init(f'body.{i}.weight',w[f'body.{i}.weight'].reshape(-1,1,1))])
        i+=1
    h=g.op('DepthToSpace',[h],blocksize=4,mode='CRD')
    up=g.op('Resize',[x,'',g.const([1,1,4,4])],mode='nearest')
    o=g.op('Add',[h,up]);g.save(o,'compact.onnx')
def rrdb():
    w=load('x4anime.pth')['params_ema'];g=G(w);s02=g.const(0.2)
    f=g.conv('x','conv_first');h=f;b=0
    while f'body.{b}.rdb1.conv1.weight' in w:
        inp=h
        for r in (1,2,3):
            p=f'body.{b}.rdb{r}.';xs=[h]
            for c in range(1,6):
                cat=xs[0] if len(xs)==1 else g.op('Concat',xs,axis=1)
                y=g.conv(cat,p+f'conv{c}')
                if c<5:y=g.lrelu(y);xs.append(y)
            h=g.op('Add',[g.op('Mul',[y,s02]),h])
        h=g.op('Add',[g.op('Mul',[h,s02]),inp]);b+=1
    h=g.op('Add',[f,g.conv(h,'conv_body')])
    sc=g.const([1,1,2,2])
    h=g.lrelu(g.conv(g.op('Resize',[h,'',sc],mode='nearest'),'conv_up1'))
    h=g.lrelu(g.conv(g.op('Resize',[h,'',sc],mode='nearest'),'conv_up2'))
    o=g.conv(g.lrelu(g.conv(h,'conv_hr')),'conv_last');g.save(o,'rrdb.onnx')
compact();rrdb();print('ok')
