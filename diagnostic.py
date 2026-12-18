def check(w):
 import sys,numpy as np,time,traceback,tempfile
 from pathlib import Path
 import audio,stems,app
 try:
  w.update();assert w.ai.winfo_ismapped();assert w.online.winfo_ismapped()
  p=Path(sys.argv[2]);x=audio.load(str(p),48000);x=x[min(55*48000,len(x)//2):][:48000*10].copy();w.source=p;w.track=p.stem;w.b=x;w.refresh();w.split();end=time.time()+120
  while w.busy and time.time()<end:w.update();time.sleep(.02)
  assert w.original is not None and w.b.shape==x.shape and np.std(x-w.b)>.0001
  with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
   for v in (False,True):
    name=str(Path(d)/('voice.flac' if v else 'music.flac'));from tkinter import filedialog,messagebox
    filedialog.asksaveasfilename=lambda **kw:name
    messagebox.showinfo=lambda *a:None
    w.savepart(v)
    while w.busy and time.time()<end:w.update();time.sleep(.02)
    assert audio.load(name,48000).shape==x.shape
  w.findlyrics();a=w.helper
  while not a.text and time.time()<end:w.update();time.sleep(.03)
  assert a.text;a.apply();w.update();assert len(w.lyrics.sheet.rows)>2
  w.destroy();return 0
 except Exception:
  traceback.print_exc();return 2
