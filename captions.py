import re,bisect
from pathlib import Path
from itertools import groupby

class Sheet:
 def __init__(self,rows):
  self.rows=[]
  for start,items in groupby(sorted(rows,key=lambda x:x[0]),lambda x:x[0]):
   group=list(items);self.rows.append((start,max(x[1] for x in group),'\n'.join(dict.fromkeys(x[2] for x in group if x[2]))))
  self.times=[r[0] for r in self.rows]
  if not any(r[2] for r in self.rows):raise ValueError('没有找到带时间戳的歌词，请选择 LRC 或 SRT。')
 def at(self,ms):
  i=bisect.bisect_right(self.times,ms)
  return (self.rows[i-1][2] if i and ms<self.rows[i-1][1] else '',next((x[2] for x in self.rows[i:] if x[2]),''))

def stamp(s):
 a,b,*c=re.split('[.,:]',s);return (int(a)*60+int(b))*1000+int((c[0]+'000')[:3] if c else 0)
def parse(text):
 text=text.replace('\r','').strip('\ufeff');rows=[]
 tc=r'\d+:\d\d:\d\d[.,]\d{1,3}'
 def full(s):
  h,t=s.split(':',1);return int(h)*3600000+stamp(t)
 for part in re.split(r'\n[ \t]*\n+',text):
  m=re.search(f'({tc})[ \\t]*-->[ \\t]*({tc})[^\\n]*\\n',part)
  if m:rows.append((full(m[1]),full(m[2]),re.sub('<[^>]+>','',part[m.end():]).strip()))
 if not rows:
  tag=re.compile(r'\[(\d+:\d{2}(?:[.:,]\d{1,3})?)\]');off=re.search(r'\[offset:\s*([+-]?\d+)\]',text,re.I);offset=int(off[1]) if off else 0
  for line in text.splitlines():
   words=re.sub(r'<\d+:\d+[.:]\d+>','',tag.sub('',line)).strip()
   for ts in tag.findall(line):rows.append((stamp(ts)-offset,float('inf'),words))
 return Sheet(rows)

def read(path):
 data=Path(path).read_bytes()
 if len(data)>4000000:raise ValueError('字幕文件过大')
 if data.startswith((b'\xff\xfe',b'\xfe\xff')):return parse(data.decode('utf16'))
 try:text=data.decode('utf-8-sig')
 except UnicodeError:text=data.decode('gb18030')
 return parse(text)
