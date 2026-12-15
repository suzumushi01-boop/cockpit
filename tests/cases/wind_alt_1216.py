import os,asyncio,json
# 2026-12-16 総司令「海抜が左上と下で10m違う」「風の速度を 1・5・8・12・16・20・25・30 m/s の色に。地図の白い風も着色」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'getelevation.php' in u:return await r.fulfill(body='{"elevation":8.4,"hsrc":"5m"}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    c=await pg.evaluate("[0.5,3,6,10,14,18,22,27,35].map(v=>__qa.wfRGB(v).join('/')).join(' ')")
    ok=c.split(' ')[0]=='90/180/255' and c.split(' ')[3]=='235/215/60' and c.split(' ')[8]=='105/25/150' and len(set(c.split(' ')))==9
    print('OK windColor' if ok else 'NG windColor %s'%c)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.983,accuracy:5,altitude:18.3,altitudeAccuracy:10,speed:0,heading:0}})")
    await pg.evaluate("__qa.altTickT()");await pg.wait_for_timeout(1500)
    a=await pg.evaluate("document.getElementById('n-alt').textContent+'|'+document.getElementById('n-alts').textContent")
    await pg.click('#n-alt');await pg.wait_for_timeout(1300)
    g=await pg.evaluate("document.getElementById('n-alt').textContent+'|'+document.getElementById('n-alts').textContent")
    print('OK altDem' if a=='8| 地図' and g.endswith('| GPS') and g.split('|')[0] not in ('8','---') else 'NG altDem %s %s'%(a,g))
    r=await pg.evaluate("(()=>{const a=document.getElementById('wft-la');a.value='0.8';a.dispatchEvent(new Event('input'));return document.getElementById('wf-l-big').value})()")
    print('OK windLA' if r=='0.8' else 'NG windLA %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
