import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-01 総司令の指定：地図の種類に 航空写真・地形（色別標高＋陰影）・夜（黒地）・明治の低湿地 を追加。順に切り替えて、正しいタイルを読みに行き、出典を出し、ほかの表示より下にあること
WANT={'航空写真':['seamlessphoto/'],'地形':['relief/','hillshademap/'],'夜':['pale/'],'明治の低湿地':['pale/','swale/']}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));req=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      req.append(u);return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    await pg.evaluate("__qa.setSt({gps:true,lat:35.70,lon:140.00})")
    seen={};order=[]
    for _ in range(15):   # 種類が増えても一周する（2026-12-24 写真くっきりで14種類）
      req.clear();await pg.evaluate("document.getElementById('b-base').click()");await pg.wait_for_timeout(1200)
      n=(await pg.evaluate("document.getElementById('b-base').textContent")).replace('地図 ','')
      order.append(n)
      at=await pg.evaluate("(document.querySelector('.attr')||{}).textContent||''")
      dark=await pg.evaluate("!!document.querySelector('#map .base.dark')")
      seen.setdefault(n,{'req':set(),'attr':at,'dark':dark})
      for u in req:
        for k in ('seamlessphoto/','relief/','hillshademap/','pale/','swale/'):
          if '/xyz/'+k in u:seen[n]['req'].add(k)
    print('OK cycleAll' if {'道路','標準','淡色','航空写真','地形','夜','明治の低湿地'}<=set(order) else 'NG cycleAll %s'%order)
    bad=[n for n,ks in WANT.items() if n not in seen or not set(ks)<=seen[n]['req']]
    print('OK tiles' if not bad else 'NG tiles %s'%{n:seen.get(n,{}).get('req') for n in bad})
    print('OK attribution' if all('国土地理院' in seen[n]['attr'] for n in WANT if n in seen) else 'NG attribution %s'%{n:seen[n]['attr'][:20] for n in WANT if n in seen})
    print('OK darkClass' if seen.get('夜',{}).get('dark') and not seen.get('航空写真',{}).get('dark') else 'NG darkClass')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
