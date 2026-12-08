from playwright.sync_api import sync_playwright
import pathlib,random
random.seed(3)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
  pg=b.new_page(viewport={'width':390,'height':844});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  pg.goto(pathlib.Path('toss3.html').resolve().as_uri()+'#auto=1');pg.wait_for_timeout(1500)
  pg.evaluate("__left()")
  stats={'ok':0,'mismatch':0};log=[]
  for k in range(24):
    for _ in range(60):
      d=pg.evaluate("__st()")
      if d['st']=='ready' and d['en']>.95: break
      pg.wait_for_timeout(100)
    d=pg.evaluate("__st()");w=[d["w"],d["wz"]]
    best=pg.evaluate(f"__need({w[0]},{w[1]})")
    if not best: log.append(('nobest',w));continue
    mode=k%3; pc=(best['pmin']+best['pmax'])/2
    if mode==1: pc=best['pmax']+12
    if mode==2: pc=best['pmin']-12
    before=pg.evaluate("__st().score")
    r=pg.evaluate(f"__throwPA({pc/100},{best['aim']})")
    pg.wait_for_timeout(2500)
    after=pg.evaluate("__st().score")
    actual=after>before
    if r and r['pred']==actual: stats['ok']+=1
    else: stats['mismatch']+=1;log.append((k,mode,r,actual,best))
    pg.evaluate("__left()")
  print(stats,log[:5],errs);b.close()
