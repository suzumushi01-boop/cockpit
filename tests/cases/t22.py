import os
import asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'amedastable' in u:return await r.fulfill(body=json.dumps({"1":{"kjName":"A","lat":[35,42],"lon":[140,0]},"2":{"kjName":"B","lat":[35,40],"lon":[140,5]}}),content_type='application/json')
      if 'latest_time' in u:return await r.fulfill(body='2026-11-29T12:00:00+09:00')
      if 'amedas/data/map' in u:return await r.fulfill(body=json.dumps({"1":{"wind":[3,0],"windDirection":[8,0]},"2":{"wind":[4,0],"windDirection":[9,0]}}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(1500)
    await pg.evaluate("(document.querySelector('.tgtb[data-v=big]')||{click(){}}).click()");await pg.wait_for_timeout(3000)
    print('shown',await pg.evaluate("!document.getElementById('wft').hidden"))
    await pg.evaluate("document.getElementById('wft-x').click()");await pg.wait_for_timeout(200)
    print('after x',await pg.evaluate("!document.getElementById('wft').hidden"),await pg.evaluate("document.getElementById('wft-on').checked"))
    await pg.evaluate("const c=document.getElementById('wft-on');c.checked=true;c.dispatchEvent(new Event('change'))");await pg.wait_for_timeout(200)
    print('after on',await pg.evaluate("!document.getElementById('wft').hidden"))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
