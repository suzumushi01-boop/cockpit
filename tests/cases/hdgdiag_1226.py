import os,asyncio
# 2026-12-26 総司令「iPhone16Pro黒だけ、カニみたいに横走り」：画面の診断に、向きの元（GPSの向き・動いた向き・コンパス・地図の回転）を出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{const n=Date.now();__qa.gpsOk({timestamp:n,coords:{latitude:35.7000,longitude:140.0000,accuracy:5,altitude:5,speed:6,heading:155}});__qa.gpsOk({timestamp:n+3000,coords:{latitude:35.7001,longitude:140.0003,accuracy:5,altitude:5,speed:6,heading:155}})})()")
    await E("document.getElementById('scr-diag').click()");await pg.wait_for_timeout(200)
    o=await E("document.getElementById('scr-out').textContent")
    ok='方位：元 AUTO' in o and 'GPSの向き 155°' in o and '動いた向き ' in o and '動いた向き --' not in o
    print('OK hdgDiag' if ok else 'NG hdgDiag %s'%o[:400])
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
