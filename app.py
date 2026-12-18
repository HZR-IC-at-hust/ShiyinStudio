import tkinter as tk,ctypes,queue,threading,os
from tkinter import ttk,filedialog as fd,messagebox as mb
from tkinter.scrolledtext import ScrolledText
import qq
from pathlib import Path
try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:pass
BG='#101725';FG='#eff5ff';CARD='#1c2a40';MINT='#5ce2c1';DIM='#b0c1da'
class App(tk.Toplevel):
 def __init__(self,owner):
  super().__init__(owner);self.owner=owner;self.transient(owner);self.grab_set();self.title('拾音歌词助手  ·  QQ 音乐');self.iconbitmap(str(Path(__file__).with_name('studio.ico')));self.configure(bg=BG,padx=20,pady=15);self.option_add('*Font','{Microsoft YaHei UI} 10');self.option_add('*TCombobox*Listbox.font','{Microsoft YaHei UI} 10');self.jobs=queue.Queue();self.busy=False;self.text='';self.q=tk.StringVar();self.status=tk.StringVar(value='在 QQ 音乐中播放一首歌，或输入歌名、歌手、单曲链接。');self.items=[];self.cache={};self.folder=Path.home()/'Music';self.target=None
  def row():
   f=tk.Frame(self,bg=BG);f.pack(fill='x',pady=6);return f
  def btn(f,t,fn,primary=False):
   b=tk.Button(f,text=t,bg=MINT if primary else '#314462',fg=BG if primary else FG,relief='flat',bd=0,padx=14,pady=7,command=fn,cursor='hand2');b.pack(side='right',padx=3);return b
  f=row();tk.Label(f,text='拾音   /   同步歌词',bg=BG,fg=MINT,font=('Microsoft YaHei UI',15,'bold')).pack(side='left');self.now=btn(f,'读取正在播放',self.current,True);self.local=btn(f,'按伴奏找词',self.music)
  f=row();self.go=btn(f,'搜索 / 解析',self.lookup);self.entry=tk.Entry(f,textvariable=self.q,bg=CARD,fg=FG,insertbackground=MINT,relief='flat',width=46);self.entry.pack(side='left',fill='x',expand=True,ipady=8);self.entry.bind('<Return>',lambda e:self.lookup())
  f=row();tk.Label(f,text='歌曲版本   ',bg=BG,fg=DIM).pack(side='left');self.combo=ttk.Combobox(f,state='disabled',width=45);self.combo.pack(fill='x',expand=True,ipady=4);self.combo.bind('<<ComboboxSelected>>',lambda e:self.load())
  self.info=tk.Label(self,textvariable=self.status,anchor='w',justify='left',bg=BG,fg=DIM,wraplength=710);self.info.pack(fill='x',pady=5)
  f=row();self.save=btn(f,'保存 LRC',self.export,True);self.same=btn(f,'与伴奏同名保存',lambda:self.export(True));btn(f,'打开目录',lambda:os.startfile(str(self.folder)));self.send=btn(f,'应用到录音室',self.apply,True)
  self.view=ScrolledText(self,width=58,height=13,bg=CARD,fg=FG,relief='flat',bd=0,padx=12,pady=10,wrap='word',spacing3=4,state='disabled');self.view.pack(fill='both',expand=True,pady=5);self.view.tag_config('stamp',foreground=MINT);self.show('');self.after(70,self.tick);self.entry.focus_set()
 def apply(self):
  from captions import parse
  lyrics=self.owner.lyrics;lyrics.sheet=parse(self.text);lyrics.lines=('','');lyrics.move(0);lyrics.draw();self.owner.note.config(text='已应用同步歌词 · 可在试听时调节歌词时间。');self.destroy()
 def show(self,text):
  self.send.config(state='normal' if text and self.owner.source else 'disabled')
  self.text=text;self.view.config(state='normal');self.view.delete('1.0','end')
  for line in text.splitlines():
   m=qq.TAG.match(line)
   if m:self.view.insert('end',m[0]+'   ','stamp');line=line[m.end():]
   self.view.insert('end',line+'\n')
  self.view.config(state='disabled');self.save.config(state='normal' if text else 'disabled');self.same.config(state='normal' if text else 'disabled')
 def lock(self,value):
  self.busy=value
  for b in (self.now,self.local,self.go,self.entry):b.config(state='disabled' if value else 'normal')
  self.combo.config(state='disabled' if value or not self.items else 'readonly')
 def run(self,fn,done):
  self.lock(True);self.show('');self.status.set('正在查询 QQ 音乐…')
  def work():
   try:self.jobs.put((done,fn()))
   except Exception as e:self.jobs.put((None,str(e) if isinstance(e,ValueError) else '网络请求失败，请检查网络或稍后重试。'))
  threading.Thread(target=work,daemon=True).start()
 def tick(self):
  self.after(70,self.tick)
  if not self.jobs.empty():
   fn,value=self.jobs.get();self.lock(False)
   if fn:fn(value)
   else:self.status.set(value[:110])
 def current(self):
  try:self.q.set(qq.playing())
  except ValueError as e:self.status.set(str(e));return
  self.lookup()
 def choose(self):
  p=fd.askopenfilename(title='选择本地伴奏文件',initialdir=self.folder,filetypes=[('音频','*.mp3 *.flac *.wav *.ogg *.m4a *.aac *.wma *.opus *.mgg *.mflac')]);return Path(p) if p else None
 def music(self):
  p=self.choose()
  if p:self.q.set(qq.re.sub(r'[(（]?伴奏[版)）]?|_EM$','',p.stem).strip());self.lookup(p)
 def lookup(self,target=None):
  q=self.q.get().strip()
  if self.busy or not q:return
  self.target=target;self.combo.set('');self.items=[]
  def found(items):
   self.items=items;self.combo.config(values=['   ·   '.join(filter(None,x[1:])) for x in items]);self.combo.current(0);self.load()
  self.run(lambda:qq.search(q),found)
 def load(self):
  mid=self.items[self.combo.current()][0]
  def done(x):
   self.cache[mid]=x;self.show(x);self.status.set(f'已获取 {len(qq.TAG.findall(x))} 个时间戳   ·   请核对歌手和版本，现场版可能与原版不同步。')
  if mid in self.cache:self.lock(False);done(self.cache[mid])
  else:self.run(lambda:qq.fetch(mid),done)
 def export(self,same=False):
  if same:
   p=self.target or self.choose()
   if not p:return
   p=p.with_suffix('.lrc')
   if p.exists() and not mb.askyesno('确认覆盖',f'已有同名歌词，是否覆盖？\n{p}'):return
  else:
   p=fd.asksaveasfilename(initialdir=self.folder,initialfile=qq.filename(self.text,self.items[self.combo.current()][1]),defaultextension='.lrc',filetypes=[('同步歌词','*.lrc')])
   if not p:return
   p=Path(p)
  try:qq.write(p,self.text);self.folder=p.parent;self.status.set('已保存：'+str(p))
  except Exception as e:mb.showerror('保存失败',str(e))
