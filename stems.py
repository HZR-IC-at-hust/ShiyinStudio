import numpy as np,av
from pathlib import Path
N=6144;H=1024;L=255*H;M=N//2;STEP=L-2*M;W=np.hanning(N+1)[:-1].astype('f')
def convert(x,src,dst):
 r=av.AudioResampler(format='flt',layout='stereo',rate=dst);out=[]
 for i in range(0,len(x),65536):
  f=av.AudioFrame.from_ndarray(np.ascontiguousarray(x[i:i+65536].reshape(1,-1)),format='flt',layout='stereo');f.sample_rate=src
  out.extend(z.to_ndarray().reshape(-1,2) for z in r.resample(f))
 out.extend(z.to_ndarray().reshape(-1,2) for z in r.resample(None));return np.concatenate(out)

def infer(sess,x):
 padded=np.pad(x.T,((0,0),(M,M)),mode='reflect');frames=np.lib.stride_tricks.sliding_window_view(padded,N,axis=1)[:,::H,:]
 f=np.fft.rfft(frames*W,axis=2)[:,:,:M].transpose(0,2,1)
 z=np.stack((f.real,f.imag),axis=1).reshape(1,4,M,256).astype('f');z[:,:,:3]=0
 pred=sess.run(None,{sess.get_inputs()[0].name:z})[0][0]
 y=(pred[0::2]+1j*pred[1::2]).transpose(0,2,1)
 data=np.fft.irfft(y,n=N,axis=2)*W
 result=np.zeros((2,L+N),'f')
 for i in range(256):result[:,i*H:i*H+N]+=data[:,i,:]
 return result[:,N:L].T*(1.022/2.25)

def split(x,progress,cancel):
 import onnxruntime as ort
 opts=ort.SessionOptions();opts.intra_op_num_threads=6;opts.enable_mem_pattern=False;opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
 def session(provider):return ort.InferenceSession(str(Path(__file__).with_name('inst.onnx')),sess_options=opts,providers=[provider])
 try:s=session('DmlExecutionProvider')
 except Exception:s=session('CPUExecutionProvider')
 a=convert(x,48000,44100);b=np.zeros_like(a);over=12288;step=STEP-over;fade=np.linspace(0,1,over,dtype='f')[:,None]
 for i in range(0,len(a),step):
  if cancel():return None
  segment=np.zeros((L,2),'f');lo=max(0,i-M);hi=min(len(a),i+L-M);segment[lo-i+M:hi-i+M]=a[lo:hi]
  try:y=infer(s,segment)
  except Exception:
   if 'DmlExecutionProvider' not in s.get_providers():raise
   s=session('CPUExecutionProvider');y=infer(s,segment)
  j=min(len(a),i+STEP);k=min(over,j-i)
  if i:y[:k]=fade[:k]*y[:k]+(1-fade[:k])*b[i:i+k]
  b[i:j]=y[:j-i];progress(('GPU' if 'DmlExecutionProvider' in s.get_providers() else 'CPU')+' · '+str(int(j*100/len(a)))+'%')
  if j==len(a):break
 if cancel():return None
 out=convert(b,44100,48000)[:len(x)]
 if len(out)<len(x):out=np.pad(out,((0,len(x)-len(out)),(0,0)))
 if not np.isfinite(out).all():raise ValueError('音频分离产生异常数值')
 return out
