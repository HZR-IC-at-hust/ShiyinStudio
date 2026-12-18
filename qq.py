import re,ctypes,requests,html,json
from urllib.parse import urlsplit,urljoin,unquote
from pathlib import Path
TAG=re.compile(r'\[\d+:\d{2}(?:[.:]\d+)?\]')
HEAD={'Referer':'https://y.qq.com/','User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36'}
def playing():
 u=ctypes.windll.user32;u.FindWindowW.restype=ctypes.c_void_p;h=u.FindWindowW('QQMusic_Daemon_Wnd',None);buf=ctypes.create_unicode_buffer(1000)
 if h:u.GetWindowTextW(ctypes.c_void_p(h),buf,len(buf))
 name=buf.value.strip()
 if not name or name.lower() in ('qq音乐','qqmusic'):raise ValueError('请先在 QQ 音乐电脑版播放歌曲，或直接输入歌名。')
 return name

def identify(q):
 q=q.strip()
 if re.fullmatch(r'00[A-Za-z0-9]{12}',q):return q
 m=re.search(r'https?://[A-Za-z0-9./?%_&=+~:#-]+',q)
 if not m:return None
 url=m[0]
 for i in range(5):
  p=urlsplit(url)
  if p.scheme not in ('http','https') or p.hostname not in ('y.qq.com','i.y.qq.com','c.y.qq.com','u.y.qq.com','music.qq.com','qqmusic.qq.com'):break
  m=re.search(r'(?:/song(?:detail)?/|[?&#](?:songmid|songid|song_mid|musicid|mid)=)([0-9a-z]{14}|\d{4,13})(?![a-z0-9])',unquote(url),re.I)
  if m:return m[1]
  with requests.get(url,headers=HEAD,timeout=8,allow_redirects=False,stream=True) as r:
   if not r.is_redirect:break
   url=urljoin(url,r.headers['Location'])
 raise ValueError('无法解析链接。请从 QQ 音乐复制单曲链接，或用歌名和歌手搜索。')

def search(q):
 mid=identify(q)
 if mid:return [(mid,'链接指定的歌曲','','')]
 d={'comm':{'ct':11,'cv':4747474},'req':{'module':'music.search.SearchCgiService','method':'DoSearchForQQMusicDesktop','param':{'query':q.replace(' - ',' '),'num_per_page':10,'page_num':1,'search_type':0}}}
 r=requests.post('https://u.y.qq.com/cgi-bin/musicu.fcg',json=d,timeout=12);r.raise_for_status()
 data=r.json().get('req',{});items=data.get('data',{}).get('body',{}).get('song',{}).get('list',[])
 if not items:
  resp=requests.get('https://c.y.qq.com/splcloud/fcgi-bin/smartbox_new.fcg',params={'key':q.replace(' - ',' '),'format':'json'},timeout=10);resp.raise_for_status()
  matches=resp.json().get('data',{}).get('song',{}).get('itemlist',[])
  if matches:return [(x['mid'],x['name'],x['singer'],'') for x in matches]
 if not items:raise ValueError('未查到歌曲或服务暂不可用，请换关键词或粘贴单曲链接。')
 return [(x['mid'],x['title'],' / '.join(a['name'] for a in x['singer']),x['album']['name']) for x in items if x.get('mid')]

def fetch(mid):
 r=requests.get('https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg',params={('musicid' if mid.isdigit() else 'songmid'):mid,'format':'json','nobase64':1},headers=HEAD,timeout=12);r.raise_for_status()
 x=html.unescape(r.json().get('lyric') or '').replace('\r','').strip()
 if not TAG.search(x):raise ValueError('该版本没有可用的同步歌词，请换一个版本。')
 return x+'\n'

def filename(x,default):
 def meta(k):
  m=re.search(r'\['+k+r':([^\]\n]*)\]',x);return m[1].strip() if m else ''
 base=' - '.join(filter(None,(meta('ar'),meta('ti')))) or default
 return re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',base)[:130].strip(' .')+'.lrc'

def write(p,x):
 p=Path(p)
 if p.suffix.lower()!='.lrc' or not TAG.search(x):raise ValueError('只能保存带时间戳的 .lrc 文件')
 p.write_text(x,encoding='utf-8-sig')
