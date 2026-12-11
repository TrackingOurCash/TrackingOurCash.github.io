import math, os, concurrent.futures as cf, urllib.request
Z=6
def tx(lon): return int((lon+180)/360*2**Z)
def ty(lat):
    r=math.radians(lat); return int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**Z)
xs=range(tx(-142),tx(-51)+1); ys=range(ty(84),ty(41)+1)
jobs=[(x,y) for x in xs for y in ys]
def get(j):
    x,y=j; p=f'/home/user/redesign/tiles/{Z}_{x}_{y}.png'
    if os.path.exists(p): return
    for _ in range(4):
        try:
            urllib.request.urlretrieve(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png',p); return
        except Exception as e: err=e
    print('fail',j,err)
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(get,jobs))
print(len(jobs), xs, ys)
