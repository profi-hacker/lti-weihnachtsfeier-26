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
  ev("__T.set(0,0,.2)");best=min(range(0,101),key=lambda q:ev(f"__T.sim({q/100},0)")['d'] if ev(f"__T.sim({q/100},0)") else 9)
  pa=ev(f"__T.path({best/100},0)")
  chk('Flugzeit 1,1 bis 1,35 s',1.1<=pa['t']<=1.35,round(pa['t'],2))
  chk('Bogenhöhe mind. 1,1 m',pa['top']>=1.1,round(pa['top'],2))
  chk('Kraft ohne Wind 45 bis 60 %',45<=best<=60,best)
  # 2 Abdrift
  ev("__T.set(1,0,.2)");dr=ev(f"__T.path({best/100},0)")['X']
  chk('Abdrift je Windstärke mind. 0,65 m',dr>=.65,round(dr,2))
  ev("__T.set(0,2,.2)");r=ev(f"__T.path({best/100},0)")['Z'];ev("__T.set(0,-2,.2)");r2=ev(f"__T.path({best/100},0)")['Z']
  chk('Rückenwind 2 trägt mind. 0,5 m weiter',r-2.15>=.5,round(r-2.15,2));chk('Gegenwind 2 bremst mind. 0,35 m',2.15-r2>=.35,round(2.15-r2,2))
  # 3 Stufen
  def solve(wx,wz,hr):
    ev(f"__T.set({wx},{wz},{hr})")
    return ev("""(()=>{let best=null;for(let a=-64;a<=64;a++){const ok=[];for(let q=0;q<=100;q++){const r=__T.sim(q/100,a);if(r&&r.hit)ok.push(q)}if(ok.length&&(!best||ok.length>best.n))best={a,n:ok.length,lo:ok[0],hi:ok[ok.length-1]}}
      if(best){const pc=(best.lo+best.hi)/200;const as=[];for(let a=-64;a<=64;a+=.5){const r=__T.sim(pc,a);if(r&&r.hit)as.push(a)}best.aw=as.length?as[as.length-1]-as[0]:0;best.side=__T.path(pc,best.a).side}return best})()""")
  STG=ev("__T.stg()");prev=1
  for k,S in enumerate(STG):
    rates=[];info=[]
    for m in (S['w'][0],S['w'][1]):
      for dev in ([0] if S['z']==0 else [0,-S['z'],S['z']]):
        th=math.pi/2+dev*math.pi/2;wx,wz=m*math.sin(th),m*math.cos(th)
        s=solve(wx,wz,S['r'])
        if not s: chk(f'Stufe {k+1} lösbar bei Wind {m} dev {dev}',False,None);continue
        hits=0;N=60
        for _ in range(N):
          r=ev(f"__T.sim({((s['lo']+s['hi'])/2+random.gauss(0,5))/100},{s['a']+random.gauss(0,3.5)})");hits+=bool(r and r['hit'])
        rates.append(hits/N);info.append((round(m,1),dev,s['a'],s['lo'],s['hi'],round(s['aw'],1)))
        if s['hi']>95 or s['lo']<8 or s['side']>1.0: chk(f'Stufe {k+1} im spielbaren Bereich',False,s)
    avg=sum(rates)/len(rates)
    print(f'     Stufe {k+1}: Trefferquote Mensch ~{avg:.0%}  (Wind,Richtung,Winkel,Kraft von,bis,Winkelfenster) {info}')
    chk(f'Stufe {k+1} Quote zwischen 35 und 92 %',.35<=avg<=.92,f'{avg:.0%}');chk(f'Stufe {k+1} nicht leichter als vorher',avg<=prev+.06,f'{avg:.0%}');prev=avg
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
