import zipfile,pickle,numpy as np,io,sys
class Stor:
    def __init__(s,key,dtype):s.key=key;s.dtype=dtype
DT={'FloatStorage':np.float32,'HalfStorage':np.float16,'LongStorage':np.int64}
def load(path):
    z=zipfile.ZipFile(path);names=z.namelist();pre=names[0].split('/')[0]
    class U(pickle.Unpickler):
        def find_class(s,mod,name):
            if mod=='torch._utils' and name=='_rebuild_tensor_v2':
                def f(st,off,size,stride,*a):
                    buf=np.frombuffer(z.read(f'{pre}/data/{st.key}'),dtype=st.dtype)
                    if len(size)==0:return buf[off]
                    return np.lib.stride_tricks.as_strided(buf[off:],shape=size,strides=[x*buf.itemsize for x in stride]).copy()
                return f
            if mod=='torch' and name.endswith('Storage'):return name
            if mod=='collections' and name=='OrderedDict':
                import collections;return collections.OrderedDict
            return super().find_class(mod,name)
        def persistent_load(s,pid):
            _,typ,key,loc,n=pid;return Stor(key,DT[typ if isinstance(typ,str) else typ])
    return U(io.BytesIO(z.read(f'{pre}/data.pkl'))).load()
if __name__=='__main__':
    d=load(sys.argv[1]);print(d.keys() if hasattr(d,'keys') else type(d))
    if 'params' in d:d=d['params']
    if 'params_ema' in d:d=d['params_ema']
    for k,v in list(d.items())[:8]:print(k,v.shape)
    print(len(d))
