"""Messlatte für den Maultaschen-Toss. Aufruf: python3 tools/messlatte.py toss4.html
Prüft Fluggefühl (Zeit, Bogen, Abdrift), Lösbarkeit und Trefferquote je Stufe und ob das Spiel der Vorhersage folgt."""
from playwright.sync_api import sync_playwright
import pathlib,sys,math,random
random.seed(7);f=sys.argv[1];fails=[]
def chk(name,ok,val):
  print(('OK  ' if ok else 'FAIL'),name,val)
  if not ok:fails.append(name)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
  pg=b.new_page(viewport={'width':390,'height':844});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  pg.goto(pathlib.Path(f).resolve().as_uri()+'#auto=1');pg.wait_for_timeout(1500)
  ev=pg.evaluate
  # 1 Fluggefühl ohne Wind
  ev("__T.set(0,0,.2,0)");best=min(range(0,101),key=lambda q:ev(f"__T.sim({q/100},0)")['d'] if ev(f"__T.sim({q/100},0)") else 9)
  pa=ev(f"__T.path({best/100},0)")
  chk('Flugzeit 1,1 bis 1,35 s',1.1<=pa['t']<=1.35,round(pa['t'],2))
  chk('Bogenhöhe mind. 1,1 m',pa['top']>=1.1,round(pa['top'],2))
  chk('Kraft ohne Wind 45 bis 60 %',45<=best<=60,best)
  # 2 Abdrift
  ev("__T.set(1,0,.2)");dr=ev(f"__T.path({best/100},0)")['X']
  chk('Abdrift je Windstärke mind. 1,2 m',dr>=1.2,round(dr,2))
  ev("__T.set(0,2,.2)");r=ev(f"__T.path({best/100},0)")['Z'];ev("__T.set(0,-2,.2)");r2=ev(f"__T.path({best/100},0)")['Z']
  chk('Rückenwind 2 trägt mind. 0,5 m weiter',r-2.15>=.5,round(r-2.15,2));chk('Gegenwind 2 bremst mind. 0,35 m',2.15-r2>=.35,round(2.15-r2,2))
  SOLVE="""(()=>{let best=null;for(let a=-64;a<=64;a++){const ok=[];for(let q=0;q<=100;q++){const r=__T.sim(q/100,a);if(r&&r.hit)ok.push(q)}if(ok.length&&(!best||ok.length>best.n))best={a,n:ok.length,lo:ok[0],hi:ok[ok.length-1]}}return best})()"""
  # 3 Stufen
  def solve(wx,wz,hr):
    ev(f"__T.set({wx},{wz},{hr})")
    return ev("""(()=>{let best=null;for(let a=-64;a<=64;a++){const ok=[];for(let q=0;q<=100;q++){const r=__T.sim(q/100,a);if(r&&r.hit)ok.push(q)}if(ok.length&&(!best||ok.length>best.n))best={a,n:ok.length,lo:ok[0],hi:ok[ok.length-1]}}
      if(best){const pc=(best.lo+best.hi)/200;const as=[];for(let a=-64;a<=64;a+=.5){const r=__T.sim(pc,a);if(r&&r.hit)as.push(a)}best.aw=as.length?as[as.length-1]-as[0]:0;best.side=__T.path(pc,best.a).side}return best})()""")
  STG=ev("__T.stg()");W=ev("__T.wind()");prev=1
  for k,S in enumerate(STG):
    rates=[]
    for wi in range(14):
      m=W[0]+(W[1]-W[0])*((wi%7)/6);th=[0,math.pi,math.pi/2,-math.pi/2,.8,2.4,-1.9][wi%7] if wi<7 else random.uniform(-math.pi,math.pi)
      if wi<7 and wi<2: m=W[1]
      wx,wz=m*math.sin(th),m*math.cos(th);ev(f"__T.set({wx},{wz},{S['r']},{S['reach']})")
      s=ev(SOLVE)
      if not s: chk(f'Stufe {k+1} lösbar bei Wind {m:.1f} Richtung {th:.1f}',False,None);continue
      if s['hi']>95 or s['lo']<8: chk(f'Stufe {k+1} Kraft im Bereich',False,s)
      hits=0;N=50
      for _ in range(N):
        r=ev(f"__T.sim({((s['lo']+s['hi'])/2+random.gauss(0,5))/100},{s['a']+random.gauss(0,3.5)})");hits+=bool(r and r['hit'])
      rates.append(hits/N)
    avg=sum(rates)/len(rates)
    print(f'     Stufe {k+1}: entgegenkommen {S["reach"]} m, Trefferquote Mensch ~{avg:.0%}')
    chk(f'Stufe {k+1} Quote zwischen 35 und 92 %',.35<=avg<=.92,f'{avg:.0%}');chk(f'Stufe {k+1} nicht leichter als vorher',avg<=prev+.04,f'{avg:.0%}');prev=avg
  # 4 Spiel folgt der Vorhersage
  pg.reload();pg.wait_for_timeout(1500);same=0;n=0
  for k in range(12):
    for _ in range(80):
      d=ev("__T.st()")
      if d['st']=='ready' and d['en']>.95: break
      pg.wait_for_timeout(100)
    if d['ended']:break
    ev("__T.more()");w,wz,hr=d['w'],d['wz'],d['hr'];s=ev(f"""(()=>{{let best=null;for(let a=-64;a<=64;a++){{const ok=[];for(let q=0;q<=100;q++){{const r=__T.sim(q/100,a);if(r&&r.hit)ok.push(q)}}if(ok.length&&(!best||ok.length>best.n))best={{a,n:ok.length,lo:ok[0],hi:ok[ok.length-1]}}}}return best}})()""")
    pc=(s['lo']+s['hi'])/2+(0,14,-14)[k%3];pred=ev(f"__T.fire({pc/100},{s['a']})");pg.wait_for_timeout(3200)
    act=ev("__T.st()")['score']>d['score'];n+=1;same+=(pred==act)
  chk('Spiel = Vorhersage',same==n and n>=8,f'{same}/{n}');chk('keine Skriptfehler',not errs,errs)
  b.close()
print('ERGEBNIS:','ALLES OK' if not fails else fails)
