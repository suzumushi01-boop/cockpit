import os,asyncio,json
# 2026-12-15 総司令「2点間距離計：直線距離と道なりの距離」「海抜も表示」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;J=lambda o:r.fulfill(body=json.dumps(o),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'getelevation.php' in u:return await J({"elevation":(12.3 if 'lat=35.69400' in u else 18.0),"hsrc":"5m"})
      if 'router.project-osrm.org' in u:return await J({"code":"Ok","routes":[{"distance":480,"duration":60,"geometry":{"coordinates":[[139.9831,35.694],[139.985,35.6945],[139.9862,35.6958]]},"legs":[{"steps":[]}]}]})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    d0=await pg.evaluate("getComputedStyle(document.getElementById('measb')).display")
    await pg.evaluate("document.getElementById('b-meas').click()");vis=await pg.evaluate("!document.getElementById('measb').hidden")
    e=await pg.evaluate("__qa.elevAt(35.694,139.9831)")
    await pg.evaluate("__qa.measAdd([35.694,139.9831])");await pg.evaluate("__qa.measAdd([35.6958,139.9862])");await pg.wait_for_timeout(500)
    t=await pg.evaluate("document.getElementById('meas-t').textContent");n=await pg.evaluate("document.querySelectorAll('.msm').length")
    await pg.screenshot(path='/tmp/meas.png')
    print('OK measure' if vis and e==12.3 and '直線' in t and '道なり 480 m' in t and 'A 12.3m' in t and 'B 18m' in t and '+5.7m' in t and n==2 else 'NG measure %s %s %r %s'%(vis,e,t,n))
    await pg.evaluate("document.getElementById('meas-x').click()");g=await pg.evaluate("[document.getElementById('measb').hidden,document.querySelectorAll('.msm').length,getComputedStyle(document.getElementById('measb')).display].join(',')")
    print('OK measOff' if g=='true,0,none' and d0=='none' else 'NG measOff %s %s'%(g,d0))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
