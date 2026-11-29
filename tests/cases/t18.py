import os
import json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"1","flight":"SKY711  ","t":"B738","r":"JA73NA","lat":35.6,"lon":139.9,"alt_baro":6000,"track":90,"gs":250},
 {"hex":"2","flight":"ANA61   ","t":"B788","r":"JA801A","lat":35.65,"lon":139.95,"alt_baro":9000,"track":180,"gs":250},
 {"hex":"3","t":"A21N","r":"JA211A","lat":35.62,"lon":139.85,"alt_baro":2000,"track":0,"gs":200},
 {"hex":"4","flight":"CES272","t":"A21N","lat":35.55,"lon":139.95,"alt_baro":27000,"track":0,"gs":300},
 {"hex":"5","lat":35.58,"lon":139.97,"alt_baro":3000,"track":0,"gs":200}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev' in u or 'adsb.lol' in u:return await r.fulfill(body=json.dumps(AC),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(1500)
    await pg.evaluate("document.querySelectorAll('[data-wx=ac]').forEach(b=>b.click())");await pg.wait_for_timeout(5000)
    print(await pg.evaluate("[...new Set([...document.querySelectorAll('.acm span')].map(s=>s.textContent))]"));print('ERR',errs[:3]);await b.close()
asyncio.run(main())
