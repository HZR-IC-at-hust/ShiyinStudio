import numpy as np,time,tempfile
from pathlib import Path
import audio
from tkinter import filedialog,messagebox

def check(w):
 w.update();r=48000;t=np.arange(r*2)/r;w.track='双轨测试';w.source=Path('test.wav').resolve();w.b=np.repeat((.1*np.sin(t*440*2*np.pi)).astype('f')[:,None],2,axis=1);w.v=(.1*np.sin(t*880*2*np.pi)).astype('f');w.auto=0;w.n=len(t);w.refresh();w.post();w.update();raw=w.v.copy()
 def wait():
  end=time.time()+10
  while w.busy and time.time()<end:w.update();time.sleep(.02)
  assert not w.busy
 messagebox.showinfo=lambda *a,**kw:None
 with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
  for n in (0,50,100):
   w.balance.set(n);w.update();w.mode='mix';w.limit=w.n;w.i=0;buf=np.zeros((4800,2),'f');w.callback(None,buf,len(buf),None,False);w.mode='';bg,g,_=w.params;assert np.allclose(buf[:,0],w.b[:4800,0]*bg+w.v[:4800]*g)
   p=Path(d)/f'{n}.flac';filedialog.asksaveasfilename=lambda **kw:str(p);w.save();wait();x=audio.load(str(p),r);a=np.abs(np.fft.rfft(x[:,0]))[[880,1760]];assert (a[1]<.1 if n==0 else a[0]<.1 if n==100 else min(a)>100);assert np.array_equal(w.v,raw)
   if __name__=='__main__':print(n,a)
  p=Path(d)/'重开.syin';w.project_save();wait();assert p.exists();w.v=None;w.n=0;w.dirty=False;filedialog.askopenfilename=lambda **kw:str(p);w.project_load();wait();assert np.array_equal(w.v,raw) and w.n==len(t);w.destroy()
if __name__=='__main__':
 import studio
 check(studio.App())
