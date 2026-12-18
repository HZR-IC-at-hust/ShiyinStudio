import av,numpy as np,os,tempfile

def load(path,r):
 res=av.AudioResampler(format='flt',layout='stereo',rate=r)
 chunks=[];count=0
 with av.open(path) as f:
  for frame in f.decode(audio=0):
   frame.pts=None
   for z in res.resample(frame):
    chunks.append(z.to_ndarray().reshape(-1,2));count+=z.samples
   if count>r*1800:raise ValueError('请选择 30 分钟以内的伴奏')
  chunks.extend(z.to_ndarray().reshape(-1,2) for z in res.resample(None))
 if not count:raise ValueError('未找到声音')
 return np.concatenate(chunks)

def mix(b,v,i,j,bg,voice,advance):
 y=b[i:j]*bg
 lo=max(i,-advance);hi=min(j,len(v)-advance)
 if hi>lo:y[lo-i:hi-i]+=v[lo+advance:hi+advance,None]*voice
 return np.clip(y,-1,1)

def save(path,b,v,bg,voice,advance,r,rate):
 path=os.path.abspath(path);fd,tmp=tempfile.mkstemp(dir=os.path.dirname(path),suffix='.mp3' if rate else '.flac');os.close(fd)
 try:
  with av.open(tmp,'w') as f:
   s=f.add_stream('libmp3lame' if rate else 'flac',rate=r);s.layout='stereo'
   if rate:s.bit_rate=rate*1000
   for i in range(0,len(b),16384):
    x=mix(b,v,i,min(i+16384,len(b)),bg,voice,advance)
    z=av.AudioFrame.from_ndarray(np.ascontiguousarray(x.T,dtype='float32'),format='fltp',layout='stereo');z.sample_rate=r;z.pts=i
    for p in s.encode(z):f.mux(p)
   for p in s.encode(None):f.mux(p)
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.remove(tmp)
