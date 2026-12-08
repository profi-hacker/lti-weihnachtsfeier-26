import math
def sim(pct,aim,wx,wz,P):
  v=P['v0']+pct*(P['v1']-P['v0']);th=math.radians(P['th'])
  vy=v*math.sin(th);vh=v*math.cos(th);vx=vh*math.sin(aim);vz=vh*math.cos(aim)
  X,Y,Z=0,.9,.25;h=1/480;t=0
  while t<3:
    vx+=wx*P['kw']*h;vz+=wz*(P['kz'] if wz>0 else P['kzh'])*h;vy-=P['g']*h
    pz=Z;py=Y;X+=vx*h;Y+=vy*h;Z+=vz*h;t+=h
    if py>=1.0>Y and vy<0 and math.hypot(X,Z-2.15)<P['rd']: return X,1.0,t
    if pz<P['zf']<=Z: return X,Y,t
    if Y<.78: return None
  return None
def hit(r,P): return r and abs(r[0])<P['rx'] and abs(r[1]-1.0)<P['ry']
def window(wx,wz,P):
  best=None
  for a10 in range(-90,91):
    a=math.radians(a10)
    ok=[p for p in range(0,101) if hit(sim(p/100,a,wx,wz,P),P)]
    if ok and (not best or len(ok)>best[1]):best=(a10,len(ok),min(ok),max(ok))
  # aim window at center pct
  if not best: return None
  pc=(best[2]+best[3])/2/100
  aims=[a for a in range(-90,91) if hit(sim(pc,math.radians(a),wx,wz,P),P)]
  r=sim(pc,math.radians(best[0]),wx,wz,P)
  return dict(aim=best[0],pmin=best[2],pmax=best[3],aimwin=(min(aims),max(aims)) if aims else None,t=round(r[2],2) if r else None)
P=dict(kzh=.7,rd=.17,v0=3.2,v1=6.4,th=22,g=9.81,kw=1.4,kz=1.0,zf=2.07,rx=.17,ry=.13)
import sys
for k,v in [a.split('=') for a in sys.argv[1:]]:P[k]=float(v)
for n,wx,wz in [('ruhig',0,0),('seite2',2,0),('seite4',4,0),('ruecken2',0,2),('ruecken4',0,4),('gegen2',0,-2),('gegen4',0,-4),('schraeg3',2.1,2.1)]:
  print(n,window(wx,wz,P))
