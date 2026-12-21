import os,asyncio
# 2026-12-21 総司令「表示する飛行機の種類の中に ISS とか気象衛星とか人工衛星も選べるように」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TLE="""ISS (ZARYA)
1 25544U 98067A   26354.50000000  .00010000  00000+0  18000-3 0  9990
2 25544  51.6400 120.0000 0003000  90.0000 270.0000 15.50000000 10000
HIMAWARI-9
1 41836U 16064A   26354.50000000 -.00000300  00000+0  00000+0 0  9990
2 41836   0.0300  80.0000 0001000 200.0000 100.0000  1.00270000 30000
"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    seen=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/tle?g=' in u:seen.append(u.split('g=')[1]);return await r.fulfill(body=TLE,content_type='text/plain',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    r=await E("(t=>{const L=__qa.tleParse(t);const a=__qa.satPos(L[0],Date.now()),h=__qa.satPos(L[1],Date.now());const lk=__qa.satLook(a,a.lat,a.lon);return [L.length,Math.round(a.alt),Math.round(h.alt/100)*100,Math.abs(a.lat)<=52,Math.round(lk.el)]})",TLE)
    print('OK satMath' if r[0]==2 and 380<r[1]<460 and 35600<=r[2]<=36000 and r[3] and r[4]>=85 else 'NG satMath %s'%r)
    n0=await E("document.querySelectorAll('.satm').length")
    await E("document.querySelector('[data-sat=iss]').click()");await pg.wait_for_timeout(600)
    await E("__qa.setBig&&__qa.setBig({z:5})");await E("(()=>{const c=__qa.viewCfg('mini');c.z=5})()");await pg.wait_for_timeout(300);await E("__qa.satTick()");await pg.wait_for_timeout(300)
    r=await E("[document.querySelector('[data-sat=iss]').className,JSON.parse(localStorage.getItem('cockpitnav')).sats]")
    print('OK satToggle' if n0==0 and r[0]=='on' and r[1]==['iss'] and 'stations' in seen else 'NG satToggle %s %s %s'%(n0,r,seen))
    await E("document.querySelector('[data-sat=iss]').click()");await pg.wait_for_timeout(200)
    n2=await E("document.querySelectorAll('.satm').length")
    print('OK satOff' if n2==0 else 'NG satOff %s'%n2)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
