import os,asyncio,json
# 2026-12-17 総司令「飛行機の機種でフィルターをかけたい（777・787・A350など）」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"a1","flight":"JAL72","t":"B789","alt_baro":13000,"gs":370,"track":90,"lat":35.70,"lon":139.99},
 {"hex":"a2","flight":"QTR807","t":"B77W","alt_baro":19000,"gs":350,"track":90,"lat":35.69,"lon":139.97},
 {"hex":"a3","flight":"JAL329","t":"A359","alt_baro":10000,"gs":270,"track":90,"lat":35.70,"lon":139.97}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:return await r.fulfill(body=json.dumps(AC),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("document.querySelector('[data-wx=ac]').classList.contains('on')||document.querySelector('[data-wx=ac]').click()");await pg.wait_for_timeout(3000)
    k=await pg.evaluate("['B789','B77W','A359','A21N','B38M','DH8D','C172'].map(t=>__qa.acTyKey({ty:t})).join(',')")
    print('OK tyKeys' if k=='787,777,A350,A320系,737,プロペラ機,そのほか' else 'NG tyKeys %s'%k)
    n0=await pg.evaluate("document.querySelectorAll('#nd .acm').length")
    await pg.evaluate("document.getElementById('b-accat').click()")
    await pg.evaluate("document.querySelector('[data-acty=\"777\"]').click();document.querySelector('[data-acty=\"A350\"]').click()");await pg.wait_for_timeout(300)
    n1=await pg.evaluate("document.querySelectorAll('#nd .acm').length")
    await pg.evaluate("(c=>{c.checked=false;c.dispatchEvent(new Event('change'))})(document.getElementById('acty-map'))");await pg.wait_for_timeout(200)
    n2=await pg.evaluate("document.querySelectorAll('#nd .acm').length")
    print('OK tyFilter' if n0==3 and n1==2 and n2==3 else 'NG tyFilter %s %s %s'%(n0,n1,n2))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
