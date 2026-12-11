import json, math, glob, re, numpy as np
from PIL import Image, ImageFilter
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import unary_union
OUT='/home/user/redesign/site/'
src=json.load(open('/tmp/src.json'))
con=json.load(open('/home/user/trackingourcash.github.io/data/contracts_by_riding.json'))
R=6371.0; p1,p2=math.radians(49),math.radians(77); lon0=math.radians(-96); lat0=math.radians(62)
n=math.log(math.cos(p1)/math.cos(p2))/math.log(math.tan(math.pi/4+p2/2)/math.tan(math.pi/4+p1/2))
F=math.cos(p1)*math.tan(math.pi/4+p1/2)**n/n
rho0=R*F/math.tan(math.pi/4+lat0/2)**n
def fwd(lon,lat):
    lon=np.radians(lon); lat=np.radians(lat)
    rho=R*F/np.tan(np.pi/4+lat/2)**n; th=n*(lon-lon0)
    return rho*np.sin(th), -(rho0-rho*np.cos(th))   # y down
def inv(x,y):
    y=-y; dy=rho0-y; rho=np.sign(n)*np.sqrt(x*x+dy*dy); th=np.arctan2(x,dy)
    lat=2*np.arctan((R*F/rho)**(1/n))-np.pi/2; lon=th/n+lon0
    return np.degrees(lon), np.degrees(lat)
def proj_geom(g):
    def ring(c):
        a=np.array(c); x,y=fwd(a[:,0],a[:,1]); return list(zip(x,y))
    polys=[]
    cs=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    for p in cs: polys.append(Polygon(ring(p[0]),[ring(h) for h in p[1:]]))
    return MultiPolygon(polys).buffer(0)
geoms={}
for f in src['geo']['features']:
    geoms[f['id']]=proj_geom(f['geometry'])
for f in src['geoFine']['features']:
    geoms[f['id']]=proj_geom(f['geometry'])
allb=unary_union(list(geoms.values())).bounds
minx,miny,maxx,maxy=allb; pad=60
minx-=pad;miny-=pad;maxx+=pad;maxy+=pad
print('bounds km',minx,miny,maxx,maxy)
def enc(g, tol):
    g=g.simplify(tol, preserve_topology=True)
    out=[]
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        if p.area< (tol*tol*4) : continue
        rings=[p.exterior]+list(p.interiors)
        rr=[]
        for r in rings:
            c=np.round((np.array(r.coords)-[minx,miny])*10).astype(int)  # 0.1 km units
            d=np.diff(c,axis=0,prepend=[[0,0]]).flatten().tolist()
            if len(c)>=4: rr.append(d)
        if rr: out.append(rr)
    return out
from shapely.geometry import box
B=box(minx-400,miny-400,maxx+400,maxy+400)
oth=[]
for f in src['land']['features']:
    if f['properties'].get('kind')=='other':
        try: oth.append(proj_geom(f['geometry']).intersection(B))
        except Exception as e: pass
other=unary_union(oth).simplify(1.5)
def grp(kind,tol):
    gs=[]
    for f in src['land']['features']:
        if f['properties'].get('kind')==kind:
            try: gs.append(proj_geom(f['geometry']))
            except Exception: pass
    return enc(unary_union(gs),tol)
lakes=grp('lake',0.8); urban=grp('urban',0.3)
land=unary_union([g.buffer(0.3) for g in geoms.values()]).buffer(-0.3)
# ridings
rides=[]
since=src['since']; items=src['items']; cr=con['ridings']
for num,r in src['ridings'].items():
    c=cr.get(num,{})
    g=geoms[num]; b=g.bounds; tol=max(0.08, min(1.2, math.sqrt(g.area)/400))
    mega=[t for t in c.get('top_contracts',[]) if t['v']>=1e8]
    it=items.get(num,[])
    rp=g.representative_point()
    rides.append(dict(id=num,name=r['name'],reg=r['region'],pop=r['population'],rep=r['rep'],rp=r['rep_party'],
      won=r['party_won'],ru=r['runnerup_party'],win=r['winner'],run=r['runnerup'],mv=r['margin_votes'],mp=r['margin_pts'],
      close=r['close'],sh=r.get('shares',{}),g=since.get(num,0),c=c.get('after_total',0),cb=c.get('before_total',0),
      cd=c.get('top_depts',[])[:4],mega=[[t['v'],t['who'],t['dept']] for t in mega],
      bud=[[i['amount_millions'],i['budget'],i['text'][:220],i['url']] for i in it][:6],
      bb=[round(b[0]-minx,1),round(b[1]-miny,1),round(b[2]-minx,1),round(b[3]-miny,1)],
      pt=[round(rp.x-minx,1),round(rp.y-miny,1)], geo=enc(g,tol)))
depts={d:v for d,v in con['dept_by_riding'].items()}
cities=[('Vancouver',-123.0,49.24,70),('Calgary',-114.07,51.05,45),('Edmonton',-113.5,53.54,45),('Winnipeg',-97.14,49.88,40),
 ('Toronto',-79.42,43.72,70),('Ottawa–Gatineau',-75.72,45.40,45),('Montréal',-73.68,45.52,55),('Québec',-71.3,46.82,35),('Halifax',-63.6,44.67,35),('Hamilton–Niagara',-79.6,43.2,55)]
cit=[]
for nm,lo,la,rad in cities:
    x,y=fwd(np.array(lo),np.array(la)); cit.append([nm,round(float(x)-minx,1),round(float(y)-miny,1),rad])
data=dict(W=round(maxx-minx,1),H=round(maxy-miny,1),parties=src['config']['parties'],ridings=rides,depts=depts,cities=cit,
  land=enc(land,0.6),other=enc(other,1.5),lakes=lakes,urban=urban,timeline=src['timeline'])
s=json.dumps(data,separators=(',',':'),ensure_ascii=False)
open(OUT+'data.json','w').write(s); print('data.json',len(s)//1024,'KB')
# ---- relief raster
Z=6; tiles={}
for p in glob.glob('/home/user/redesign/tiles/6_*.png'):
    _,x,y=re.findall(r'\d+',p.split('/')[-1]); tiles[(int(x),int(y))]=p
xs=sorted({k[0] for k in tiles}); ys=sorted({k[1] for k in tiles})
mos=np.zeros(((ys[-1]-ys[0]+1)*256,(xs[-1]-xs[0]+1)*256),np.float32)
for (x,y),p in tiles.items():
    a=np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    mos[(y-ys[0])*256:(y-ys[0]+1)*256,(x-xs[0])*256:(x-xs[0]+1)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
PW=3200; sc=(maxx-minx)/PW; PH=int((maxy-miny)/sc)
gx,gy=np.meshgrid(minx+(np.arange(PW)+.5)*sc, miny+(np.arange(PH)+.5)*sc)
lo,la=inv(gx,gy); la=np.clip(la,-85,85)
mx=(lo+180)/360*2**Z*256 - xs[0]*256
r=np.radians(la); my=(1-np.log(np.tan(r)+1/np.cos(r))/np.pi)/2*2**Z*256 - ys[0]*256
mx=np.clip(mx,0,mos.shape[1]-2); my=np.clip(my,0,mos.shape[0]-2)
x0=mx.astype(int); y0=my.astype(int); fx=mx-x0; fy=my-y0
h=(mos[y0,x0]*(1-fx)*(1-fy)+mos[y0,x0+1]*fx*(1-fy)+mos[y0+1,x0]*(1-fx)*fy+mos[y0+1,x0+1]*fx*fy)
bad=(mx<=0)|(mx>=mos.shape[1]-2)|(my<=0)|(my>=mos.shape[0]-2)
h=np.maximum(h,0); h[bad]=0
def blur(a,rad):
    k=np.arange(-int(rad*3),int(rad*3)+1); k=np.exp(-k*k/(2*rad*rad)); k/=k.sum()
    a=np.apply_along_axis(lambda r: np.convolve(r,k,'same'),1,a)
    return np.apply_along_axis(lambda r: np.convolve(r,k,'same'),0,a)
def shade(hh,ex):
    dzdx=np.gradient(hh,axis=1)/(sc*1000)*ex; dzdy=np.gradient(hh,axis=0)/(sc*1000)*ex
    nx,ny,nz=-dzdx,-dzdy,np.ones_like(hh); L=np.sqrt(nx*nx+ny*ny+nz*nz)
    lx,ly,lz=-0.55,-0.6,0.58; ll=math.sqrt(lx*lx+ly*ly+lz*lz)
    return (nx*lx+ny*ly+nz*lz)/L/ll - lz/ll
hb=blur(h,1.2); hbb=blur(h,6)
s=0.8*shade(hb,26)+0.6*shade(hbb,45)
img=np.clip(128+s*150,0,255).astype(np.uint8)
Image.fromarray(img).save(OUT+'relief.webp',quality=82)
import os; print('relief',PW,PH,os.path.getsize(OUT+'relief.webp')//1024,'KB')
# ---- latest spending feed (newest records first)
import csv, gzip
rows=[r for r in csv.DictReader(gzip.open('/home/user/trackingourcash.github.io/data/ledger/federal_grants_since_election.csv.gz','rt'))
      if r['in_source']=='1' and not r['flag'] and r['riding'] and r['start']<='2026-12-10' and float(r['value'] or 0)>=25000]
rows.sort(key=lambda r:(r['start'],float(r['value'])),reverse=True)
lat=[dict(k='g',d=r['start'],v=round(float(r['value'])),who=r['recipient'],city=r['city'],prov=r['prov'],dept=r['dept'],what=(r['title'] if r['title'] and not r['title'].strip().isdigit() and len(r['title'])>6 else r['program'])[:160],prog=r['program'][:120],
          rid=r['riding'],url=f"https://search.open.canada.ca/grants/record/{r['org']}%2C{r['ref']}%2Ccurrent") for r in rows[:45]]
cs=[]
for num,c in cr.items():
    for t in c.get('top_contracts',[]):
        if t.get('date','')<='2026-12-10' and not t.get('flag'):
            cs.append(dict(k='c',d=t['date'],v=round(t['v']),who=t['who'],city=t.get('city',''),prov='',dept=t['dept'],what=t['desc'][:160],prog='',rid=num,url=''))
cs.sort(key=lambda r:(r['d'],r['v']),reverse=True)
lat=sorted(lat+cs[:25],key=lambda r:(r['d'],r['v']),reverse=True)
data=json.loads(open(OUT+'data.json').read()); data['latest']=lat
open(OUT+'data.json','w').write(json.dumps(data,separators=(',',':'),ensure_ascii=False)); print('latest',len(lat),lat[0]['d'],lat[-1]['d'])
