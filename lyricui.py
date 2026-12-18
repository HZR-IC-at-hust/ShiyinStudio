import tkinter as tk
from tkinter import filedialog,messagebox
from captions import read
from pathlib import Path
class Lyrics:
 def __init__(self,root,f,button,label):
  self.root=root;self.sheet=None;self.shift=0;self.lines=('','');self.big=None
  self.pick=button(f,'导入歌词',self.choose);button(f,'全屏  F11',self.full);button(f,'提前',lambda:self.move(100));self.info=label(f,'  0.0 秒  ');button(f,'延后',lambda:self.move(-100));button(f,'清除',self.clear,'#30415e','right')
  self.c=tk.Canvas(root,height=116,bg='#101725',highlightthickness=0);self.c.pack(fill='x',padx=18);self.c.bind('<Configure>',self.draw);self.c.bind('<Double-1>',self.full);root.bind('<F11>',self.full)
 def move(self,n):
  self.shift=self.shift+n if n else 0;self.info.config(text='  %+.1f 秒  '%(self.shift/1000))
 def clear(self):self.sheet=None;self.move(0);self.lines=('','');self.draw()
 def auto(self,p):
  self.clear()
  for ext in ('.lrc','.srt'):
   path=Path(p).with_suffix(ext)
   if path.is_file():
    try:self.sheet=read(path);self.draw();return
    except Exception:self.root.note.config(text='同名歌词无法读取，请手动导入带时间戳的 LRC 或 SRT。')
 def choose(self):
  p=filedialog.askopenfilename(filetypes=[('同步歌词与字幕','*.lrc *.srt')])
  if p:
   try:self.sheet=read(p);self.move(0);self.draw()
   except Exception as e:messagebox.showerror('歌词读取失败',str(e))
 def update(self,ms):
  if self.sheet:
   pair=self.sheet.at(ms+self.shift)
   if pair!=self.lines:self.lines=pair;self.draw()
 def full(self,*a):
  if self.big:
   self.big.destroy();self.big=None;return
  self.big=tk.Toplevel(self.root);self.big.attributes('-fullscreen',True);self.big.configure(bg='#101725');self.big.bind('<Escape>',self.full);self.big.bind('<F11>',self.full);self.big.protocol('WM_DELETE_WINDOW',self.full);self.big.focus_set()
  self.screen=tk.Canvas(self.big,bg='#101725',highlightthickness=0);self.screen.pack(fill='both',expand=True);self.screen.bind('<Configure>',self.draw);self.screen.bind('<Double-1>',self.full);self.big.bind('<space>',lambda e:self.root.stop())
 def draw(self,*a):
  for c in ([self.c,self.screen] if self.big else [self.c]):
   c.delete('all');w=c.winfo_width();h=c.winfo_height();big=c!=self.c
   if w<80:continue
   now,nxt=self.lines if self.sheet else ('导入歌词，跟着伴奏唱','同目录、同名的 LRC 或 SRT 会自动加载')
   if not now:now='···' if nxt else '♪'
   if big:c.create_text(w/2,h*.9,text='空格停止播放或录音    ·    Esc 退出全屏',fill='#899ab4',font=('Microsoft YaHei UI',12))
   for text,y,limit,size,color in [(now,.33,.60, min(w//14,h//8) if big else 32,'#5ce2c1'),(nxt,.80 if not big else .70,.35 if not big else .27,min(w//23,h//15) if big else 21,'#afbed6')]:
    item=c.create_text(w/2,h*y,text=text,width=w-24,fill=color,justify='center')
    for px in range(size,7,-1):
     c.itemconfigure(item,font=('Microsoft YaHei UI',-px,'bold' if y==.33 else 'normal'));box=c.bbox(item)
     if not box or box[3]-box[1]<=limit*h:break
