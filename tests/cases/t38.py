import os,json,asyncio,random
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 回帰：都心のように線路と駅が多い場所（模擬：線3000本・駅300・路線80）で固まらない
random.seed(1);E=[]
for r in range(80):E.append({'type':'relation','id':r+1,'tags':{'name':'模擬線%d'%r}})
for s in range(300):E.append({'type':'node','id':10000+s,'lat':35.68+random.uniform(-.05,.05),'lon':139.77+random.uniform(-.06,.06),'tags':{'name':'駅%d'%s}})
W=[]
for w in range(3000):
  la,lo=35.68+random.uniform(-.05,.05),139.77+random.uniform(-.06,.06)
  E.append({'type':'way','id':100000+w,'geometry':[{'lat':la+i*0.0004,'lon':lo+i*0.0003} for i in range(20)]})
for w in range(3000):
  E.append({'type':'way','id':100000+w})
  for r in random.sample(range(80),3):E.append({'type':'relation','id':r+1})
OV=json.dumps({'elements':E})
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api.de' in u and 'railway' in u:return await r.fulfill(body=OV,content_type='application/json')
      if 'delay.json' in u:return await r.fulfill(body=json.dumps([{'name':'模擬線3'},{'name':'模擬線7'}]),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("__qa.setSt({gps:true,lat:35.68,lon:139.77,trk:90,hdg:90,spd:40})")
    await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(1500)
    await pg.evaluate("document.getElementById('t-big').click();document.querySelector('[data-wx=rail]').click()")
    # 12秒のあいだ、画面が止まっていた最長の時間を測る
    await pg.evaluate("window.__gap=0;let l=performance.now();(function f(){const n=performance.now();window.__gap=Math.max(window.__gap,n-l);l=n;requestAnimationFrame(f)})()")
    await pg.wait_for_timeout(12000)
    r=await pg.evaluate("({rl:(x=>({nLayers:x.nLayers||[x.lines[0].length,x.lines[1].length],ms:x.ms||0}))(__qa.rl()),gap:Math.round(window.__gap)})")
    print(r)
    print('OK fewLayers' if max(r['rl']['nLayers'])<=310 and min(r['rl']['nLayers'])>0 else 'NG fewLayers')
    print('OK fast' if r['rl']['ms']<200 else 'NG fast')
    print('OK noFreeze' if r['gap']<1500 else 'NG freeze')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
