import tkinter as tk
from tkinter import ttk,filedialog as fd,messagebox as mb
import os,sys,threading,queue,ctypes
from pathlib import Path
import sounddevice as sd,numpy as np
import audio,app,stems,re
from lyricui import Lyrics
R=48000
BG='#101725';CARD='#1b263a';FG='#f1f6ff';DIM='#afbed6';GREEN='#5ce2c1';RED='#ff8193';BTN='#30415e'
try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:pass

def clock(i):return '%02d:%02d'%divmod(i//R,60)
class App(tk.Tk):
 def __init__(self):
  super().__init__();self.title('拾音 Studio  ·  录后混音版');self.configure(bg=BG);self.iconbitmap(str(Path(__file__).with_name('studio.ico')))
  self.option_add('*Font','{Microsoft YaHei UI} 10');self.option_add('*TCombobox*Listbox.font','{Microsoft YaHei UI} 10')
  self.stream=None;self.mode='';self.busy=False;self.dirty=False;self.track='';self.b=np.empty((0,2),'f');self.v=np.empty(0,'f');self.n=self.i=self.auto=self.errors=0;self.peak=0;self.params=(.55,1.,0);self.jobs=queue.Queue();self.source=None
  def panel(col=CARD):
   f=tk.Frame(self,bg=col,padx=16,pady=5);f.pack(fill='x',padx=18,pady=3);return f
  def label(f,t,c=FG,size=10,side='left',bold=False):
   a=tk.Label(f,text=t,bg=f['bg'],fg=c,font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'));a.pack(side=side);return a
  def button(f,t,fn,c=BTN,side='left'):
   a=tk.Button(f,text=t,command=fn,bg=c,fg=FG if c==BTN else BG,activebackground=DIM,disabledforeground='#77869d',relief='flat',bd=0,padx=10,pady=6,cursor='hand2');a.pack(side=side,padx=4);return a
  def combo(f,items,width,sel=0):
   a=ttk.Combobox(f,values=items,width=width,state='readonly');a.pack(side='left',padx=5,ipady=3)
   if items:a.current(sel)
   return a
  self.original=None;self.progress='';self.abort=False;self.splitting=False
  f=panel(BG);label(f,'拾音 Studio' ,GREEN,18,bold=True);self.online=button(f,'QQ 音乐找词',self.findlyrics);self.ai=button(f,'AI 去人声',self.split,GREEN);self.stem=button(f,'保存伴奏',self.savepart);self.vocal=button(f,'保存人声',lambda:self.savepart(True));self.badge=label(f,'准备就绪',GREEN,10,'right')
  f=panel();self.pick=button(f,'导入歌曲 / 伴奏',self.choose,GREEN);self.name=label(f,'   选择本地 MP3、FLAC、WAV 或 M4A 文件',FG);self.timer=label(f,'00:00 / 00:00',DIM,10,'right')
  self.lyrics=Lyrics(self,panel(),button,label)
  self.wave=tk.Canvas(self,height=65,bg=CARD,highlightthickness=0);self.wave.pack(fill='x',padx=18);self.wave.bind('<Configure>',self.draw)
  f=panel();self.rec=button(f,'●  开始录音',lambda:self.start('rec'),RED);self.end=button(f,'■  停止',self.stop);self.listen=button(f,'试听伴奏',lambda:self.start('bg'));self.play=button(f,'回听作品',lambda:self.start('mix'));self.level=tk.Canvas(f,bg=BG,height=10,width=130,highlightthickness=0);self.level.pack(side='right');label(f,'电平  ',DIM,9,'right')
  f=panel();self.postlabel=label(f,'录后混音   ',DIM);label(f,'伴奏',GREEN);self.balance=tk.Scale(f,from_=0,to=100,orient='horizontal',showvalue=False,bg=CARD,troughcolor=BG,activebackground=RED,highlightthickness=0,bd=0,sliderlength=20,width=16,length=210);self.balance.pack(side='left',fill='x',expand=True,padx=8);self.balance.set(50);self.balance.config(command=self.adjust);self.readout=label(f,'人声 50%',RED);self.readout.config(width=10);self.resetmix=button(f,'居中',lambda:self.balance.set(50));self.psave=button(f,'保存双轨',self.project_save);self.pload=button(f,'打开双轨',self.project_load)
  api=next(x for x in sd.query_hostapis() if 'WASAPI' in x['name']);dev=sd.query_devices();self.inputs=[i for i in api['devices'] if dev[i]['max_input_channels']];self.outputs=[i for i in api['devices'] if dev[i]['max_output_channels']>=2]
  def devices(title,ids,key):
   f=panel();label(f,title+'    ',DIM);return combo(f,[dev[i]['name'] for i in ids],56,ids.index(api[key]) if api[key] in ids else 0)
  self.mic=devices('输入设备',self.inputs,'default_input_device');self.out=devices('播放设备',self.outputs,'default_output_device')
  self.scales=[]
  for title,val,lo,hi,color in [('伴奏音量',55,0,150,GREEN),('人声音量',100,0,300,RED),('人声提前',0,-500,500,DIM)]:
   f=panel();label(f,title+'    ',color);a=tk.Scale(f,from_=lo,to=hi,orient='horizontal',showvalue=False,bg=CARD,troughcolor=BG,activebackground=color,highlightthickness=0,bd=0,sliderlength=18,width=14,length=300);a.pack(side='left',fill='x',expand=True);a.set(val);b=label(f,'',FG,10,'right');b.config(width=9);self.scales.append((a,b));a.config(command=self.adjust)
  self.adjust();f=panel();label(f,'导出格式   ',DIM);self.fmt=combo(f,['FLAC 无损','MP3'],12);self.rate=combo(f,[str(x)+' kbps' for x in (96,128,160,192,224,256,320)],12,6);self.fmt.bind('<<ComboboxSelected>>',lambda e:self.refresh());self.export=button(f,'保存作品',self.save,GREEN,'right')
  f=panel(BG);self.note=label(f,'建议戴耳机。录制时只播放伴奏，录完可反复调节音量再保存。',DIM,9);self.note.config(wraplength=850);self.protocol('WM_DELETE_WINDOW',self.close);self.refresh();self.after(40,self.tick);self.update_idletasks();self.minsize(self.winfo_reqwidth(),self.winfo_reqheight());self.resizable(True,False)
 def adjust(self,*args):
  vals=[]
  for k,(a,b) in enumerate(self.scales):
   val=a.get();vals.append(val);b.config(text=f'{val:+d} ms' if k==2 else f'{val}%')
  self.base_bg=vals[0]/100
  ratio=self.balance.get() if self.n else 50
  self.readout.config(text=f'人声 {ratio}%');self.postlabel.config(fg=FG if self.n else DIM)
  new=(vals[0]/100*min(1,(100-ratio)/50),vals[1]/100*min(1,ratio/50),round(vals[2]*R/1000))
  if self.n and self.params!=new:self.dirty=True
  self.params=new
 def post(self):
  self.adjust();self.refresh()
  if self.n and not self.errors:self.note.config(text='点「回听作品」边听边调：左端只听伴奏，右端只听自己，居中保留原音量。')
 def project_save(self):
  p=fd.asksaveasfilename(initialfile=self.track+'.syin',defaultextension='.syin',filetypes=[('拾音双轨工程','*.syin')])
  if not p:return
  if Path(p).suffix.lower()!='.syin':return mb.showerror('无法保存','请使用 .syin 扩展名')
  settings=[a.get() for a,_ in self.scales]+[self.balance.get()];name=self.track
  def write():
   import tempfile
   handle,tmp=tempfile.mkstemp(dir=Path(p).parent)
   try:
    with os.fdopen(handle,'wb') as f:np.savez(f,b=self.b,v=self.v[:self.n+self.auto],n=self.n,auto=self.auto,settings=settings,title=name)
    os.replace(tmp,p)
   finally:
    if os.path.exists(tmp):os.unlink(tmp)
  def done(_):self.dirty=False;self.note.config(text='双轨已保存，下次点「打开双轨」可继续混音。')
  self.run(write,done)
 def project_load(self):
  p=fd.askopenfilename(filetypes=[('拾音双轨工程','*.syin')])
  if not p or not self.confirm():return
  def load():
   with np.load(p,allow_pickle=False) as f:
    b,v,n,d,vals,name=f['b'],f['v'],int(f['n']),int(f['auto']),f['settings'].tolist(),str(f['title'])
    if not (b.dtype==v.dtype==np.float32 and b.ndim==2 and b.shape[1]==2 and 0<n<=len(b) and d>=0 and v.shape==(n+d,) and len(vals)==4 and all(isinstance(x,int) for x in vals) and np.isfinite(b).all() and np.isfinite(v).all()):raise ValueError('双轨文件损坏')
    return b,v,n,d,vals,Path(name).name
  def done(data):
   self.balance.config(state='normal')
   for a,_ in self.scales:a.config(state='normal')
   self.b,self.v,self.n,self.auto,vals,self.track=data;self.source=Path(p);self.original=None;self.i=self.errors=0;self.name.config(text='   '+self.track[:23]);self.lyrics.auto(p);self.draw()
   for (a,_),x in zip(self.scales,vals):a.set(x)
   self.balance.set(vals[-1]);self.post();self.dirty=False
  self.run(load,done)
 def draw(self,*args):
  c=self.wave;c.delete('all');w=c.winfo_width();m=max(1,w//5)
  if len(self.b)>=m:
   h=np.max(np.abs(self.b[:len(self.b)//m*m].reshape(m,-1)),axis=1);h=h*27/max(.01,h.max())
   for j,y in enumerate(h):c.create_line(j*5+2,31-y,j*5+2,34+y,width=3,fill='#4c9e99')
  else:c.create_line(0,32,w,32,fill=BTN)
  self.cursor=c.create_line(0,0,0,65,fill=RED,width=2)
 def refresh(self):
  free=not self.busy and not self.stream;ready=free and len(self.b) and self.outputs
  for c in (self.balance,self.resetmix):c.config(state='normal' if self.n and (free or self.mode=='mix') and not self.busy else 'disabled')
  self.psave.config(state='normal' if free and self.n else 'disabled');self.pload.config(state='normal' if free else 'disabled')
  for a,_ in self.scales:a.config(state='disabled' if self.busy else 'normal')
  self.ai.config(text='取消分离' if self.splitting else ('恢复原曲' if self.original is not None else 'AI 去人声'),state='normal' if self.splitting or (free and len(self.b)) else 'disabled')
  self.online.config(state='normal' if free else 'disabled')
  for a in (self.stem,self.vocal):a.config(state='normal' if free and self.original is not None else 'disabled')
  for a,enabled in [(self.pick,free),(self.rec,ready and self.inputs),(self.listen,ready),(self.play,ready and self.n),(self.end,self.stream),(self.export,free and self.n)]:a.config(state='normal' if enabled else 'disabled')
  for a in (self.mic,self.out,self.fmt,self.rate):a.config(state='readonly' if free and (a!=self.rate or self.fmt.current()) else 'disabled')
  self.rec.config(text='●  重新录音' if self.n else '●  开始录音');self.badge.config(text='处理中…' if self.busy else {'rec':'●  录音中','bg':'试听伴奏','mix':'回听中'}.get(self.mode,'已录 '+clock(self.n) if self.n else '待录音'),fg=RED if self.mode=='rec' else GREEN)
 def findlyrics(self):
  a=self.helper=app.App(self)
  if self.source:
   a.q.set(re.sub(r'[(（]?伴奏[版)）]?|_EM$','',self.track).strip(' -_'));a.lookup(self.source)
 def split(self):
  if self.splitting:self.abort=True;self.progress='正在取消…';return
  if self.original is not None:
   self.b=self.original;self.original=None;self.i=0;self.draw();self.refresh();self.note.config(text='已恢复原曲，录音及歌词保留。');return
  self.splitting=True;self.abort=False;self.progress='加载本地模型…';self.note.config(text='本地分离中 · 完成后自动切换为伴奏，不修改原文件。')
  def report(msg):self.progress=msg
  def done(b):
   if b is None or self.abort:self.note.config(text='已取消分离，保留原曲。');return
   self.original=self.b;self.b=b;self.i=0;self.draw();self.note.config(text='已切换为 AI 伴奏，可直接录音。保存人声导出原唱，保存作品导出翻唱。')
  self.run(lambda:stems.split(self.b,report,lambda:self.abort),done)
 def savepart(self,voice=False):
  rate=int(self.rate.get().split()[0]) if self.fmt.current() else 0;ext='.mp3' if rate else '.flac'
  p=fd.asksaveasfilename(initialdir=self.source.parent,initialfile=self.track+(' - 原唱人声' if voice else ' - 伴奏')+ext,defaultextension=ext,filetypes=[(ext[1:].upper(),'*'+ext)])
  if not p:return
  if Path(p).suffix.lower()!=ext or Path(p).resolve()==self.source.resolve():return mb.showerror('保存失败','请检查格式，不要覆盖原曲。')
  def work():
   part=self.original-self.b if voice else self.b
   audio.save(p,part,np.empty(0,'f'),1/max(1.,float(np.max(np.abs(part)))),0,0,R,rate)
  self.run(work,lambda _:mb.showinfo('已保存',p))
 def confirm(self):return not self.dirty or mb.askyesno('录音尚未保存','继续会丢弃未保存的录音，确定继续？')
 def choose(self):
  p=fd.askopenfilename(filetypes=[('音频','*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.opus *.wma'),('全部','*.*')]);
  if not p or not self.confirm():return
  def done(data):
   self.original=None;self.b=data;self.source=Path(p);self.n=self.i=self.auto=0;self.v=np.empty(0,'f');self.dirty=False;self.track=Path(p).stem;self.name.config(text='   '+self.track[:23]);self.draw();self.note.config(text='原唱可点「AI 去人声」；已有伴奏可直接录音。')
   self.balance.config(state="normal");self.balance.set(50);self.adjust();self.lyrics.auto(p)
  self.run(lambda:audio.load(p,R),done)
 def run(self,fn,done):
  self.busy=True;self.refresh()
  def work():
   try:self.jobs.put((done,fn()))
   except Exception as e:self.jobs.put((None,str(e)))
  threading.Thread(target=work,daemon=True).start()
 def start(self,mode):
  if mode=='rec' and not self.confirm():return
  out=self.outputs[self.out.current()];opt=sd.WasapiSettings(auto_convert=True);s=None;old=self.v,self.n,self.auto,self.dirty
  try:
   self.i=self.errors=0;self.mode=mode;self.limit=self.n if mode=='mix' else len(self.b)
   if mode=='rec':
    mic=self.inputs[self.mic.current()];ch=min(2,sd.query_devices(mic)['max_input_channels']);s=sd.Stream(device=(mic,out),samplerate=R,channels=(ch,2),dtype='float32',extra_settings=(opt,opt),latency='low',callback=self.callback)
    self.auto=round(sum(s.latency)*R);self.v=np.zeros(len(self.b)+self.auto,'f');self.n=0;self.dirty=True;self.note.config(text='录制中 · 电平显示人声。人声音量可在回听时继续调节。')
   else:s=sd.OutputStream(device=out,samplerate=R,channels=2,dtype='float32',extra_settings=opt,latency='low',callback=lambda o,n,t,st:self.callback(None,o,n,t,st))
   if mode=='rec':self.balance.config(state='normal');self.balance.set(50);self.adjust()
   self.stream=s;s.start()
  except Exception as e:
   if s is not None:s.close()
   self.v,self.n,self.auto,self.dirty=old;self.mode='';self.stream=None;mb.showerror('设备启动失败','请检查麦克风权限、设备是否被占用，或切换设备。\n'+str(e))
  self.refresh()
 def callback(self,inp,o,n,t,st):
  if st:self.errors+=1
  i=self.i;j=min(i+n,self.limit);bg,g,shift=self.params;o.fill(0)
  if j>i:
   if self.mode=='mix':o[:j-i]=audio.mix(self.b,self.v,i,j,bg,g,self.auto+shift)
   else:np.clip(self.b[i:j]*(self.base_bg if self.mode=='bg' else bg),-1,1,out=o[:j-i])
  if inp is not None:
   end=min(i+n,len(self.v));self.v[i:end]=inp[:end-i,0];self.peak=float(np.abs(inp[:,0]).max())*g
  else:self.peak=float(np.abs(o).max())
  self.i=i+n
  if self.i>=(len(self.v) if inp is not None else self.limit):raise sd.CallbackStop
 def stop(self):
  if self.stream is None:return
  self.stream.stop();self.stream.close();self.stream=None
  if self.mode=='rec':
   self.n=min(len(self.b),max(0,self.i-self.auto));self.dirty=bool(self.n);self.note.config(text='已自动补偿设备延迟。若人声仍偏晚，向右调「人声提前」再回听。' if not self.errors else '设备报告音频中断，请回听检查，必要时关闭其他音频程序后重录。')
  recorded=self.mode=='rec';self.mode='';self.peak=0;self.refresh()
  if recorded:self.post()
 def save(self):
  rate=int(self.rate.get().split()[0]) if self.fmt.current() else 0;ext='.mp3' if rate else '.flac';p=fd.asksaveasfilename(initialfile=self.track+' - 翻唱'+ext,defaultextension=ext,filetypes=[(ext[1:].upper(),'*'+ext)])
  if not p:return
  if Path(p).suffix.lower()!=ext or Path(p).resolve()==self.source.resolve():return mb.showerror('无法保存','请使用正确的扩展名，并避免覆盖原伴奏。')
  self.adjust();bg,g,d=self.params
  def done(_):self.dirty=False;self.note.config(text='已保存：'+Path(p).name[:45]);mb.showinfo('作品已保存',p)
  self.run(lambda:audio.save(p,self.b[:self.n],self.v,bg,g,self.auto+d,R,rate),done)
 def tick(self):
  if self.splitting:self.badge.config(text=self.progress)
  if not self.jobs.empty():
   fn,x=self.jobs.get();self.busy=False;self.splitting=False
   if fn:fn(x)
   else:mb.showerror('音频处理失败',x)
   self.refresh()
  if self.stream and not self.stream.active:self.stop()
  latency=self.stream.latency if self.stream else 0
  if isinstance(latency,tuple):latency=latency[-1]
  self.lyrics.update(round(1000*max(0,min(self.i,len(self.b))/R-latency)))
  self.lyrics.pick.config(state='normal' if self.source and not self.busy else 'disabled')
  pos=min(self.i,len(self.b));self.timer.config(text=clock(pos)+' / '+clock(len(self.b)));x=self.wave.winfo_width()*pos/max(1,len(self.b));self.wave.coords(self.cursor,x,0,x,65);self.level.delete('all');self.level.create_rectangle(0,0,130*min(1,self.peak),10,fill=RED if self.peak>=.98 else GREEN,width=0);self.after(40,self.tick)
 def close(self):
  if self.busy:return
  self.stop()
  if self.confirm():self.destroy()
if __name__=='__main__':
 if sys.argv[1:]==['--test-mix']:
  import mix_test
  mix_test.check(App());sys.exit(0)
 if len(sys.argv)==3 and sys.argv[1]=='--check-with-qq':
  import diagnostic
  sys.exit(diagnostic.check(App()))
 App().mainloop()
