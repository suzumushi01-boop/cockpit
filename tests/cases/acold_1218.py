import os,asyncio,json
# 2026-12-18 総司令「15分以内なら前のデータを出そう。何分前かも表示」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"c1","flight":"JAL643","t":"B763","alt_baro":3600,"gs":260,"track":90,"lat":35.70,"lon":139.99},{"hex":"c2","flight":"ANA562","t":"A21N","alt_baro":5000,"gs":200,"track":90,"lat":35.69,"lon":139.96}]}
M={'d':AC}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:return await r.fulfill(body=json.dumps(M['d']),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({wx:{ac:true}}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(3000)
    n0=await pg.evaluate("document.querySelectorAll('#nd .acm').length")
    M['d']={'ac':[]}
    await pg.evaluate("window.acOkAt=Date.now()-5*60000;document.getElementById('b-acst').click()");await pg.wait_for_timeout(3500)
    n1=await pg.evaluate("document.querySelectorAll('#nd .acm').length");t=await pg.evaluate("document.getElementById('b-acst').textContent")
    print('OK keepOld' if n0==2 and n1==2 and '5分前のデータ' in t else 'NG keepOld %s %s %s'%(n0,n1,t))
    await pg.evaluate("window.acOkAt=Date.now()-16*60000;window.acOld=0;document.getElementById('b-acst').click()");await pg.wait_for_timeout(3500)
    n2=await pg.evaluate("document.querySelectorAll('#nd .acm').length")
    print('OK dropOld' if n2==0 else 'NG dropOld %s'%n2)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
