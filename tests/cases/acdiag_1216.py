import os,asyncio,json
# 2026-12-16 総司令「急に飛行機が見えなくなった」：全部の取得先がだめなとき、📡にどこがだめだったか出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"86d1a2","flight":"JAL123  ","r":"JA8123","t":"B738","alt_baro":5000,"gs":250,"track":180,"lat":35.70,"lon":140.02}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;J=lambda o:r.fulfill(body=json.dumps(o),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:return await r.fulfill(status=502,body='{"error":"upstream"}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'opensky-network' in u:return await J({"time":1,"states":None})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:140.0,accuracy:5,altitude:5,speed:0,heading:0}})")
    L=await pg.evaluate("[...document.querySelectorAll('#pg-lay > *')].map(e=>e.textContent).join('|')")
    await pg.evaluate("document.querySelector('.tabs [data-pg=sky]').click()")
    if not await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').classList.contains('on')"):await pg.click('.pg[data-p=sky] [data-wx=ac]')
    await pg.click('#b-acst');await pg.wait_for_timeout(3500);t=await pg.evaluate("(e=>e.dataset.full||e.textContent)(document.getElementById('b-acst'))")
    print('OK acDiag' if '中継:×' in t and 'OpenSky:×' in t and 'adsb.fi:×' in t else 'NG acDiag %s'%t)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
