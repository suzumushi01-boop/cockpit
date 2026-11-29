import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
KEY='ABCDsecretsecretsecretsecretm1kz'
async def run(p,init,classic_ok):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.tomtom.com/traffic/map/4/tile/flow' in u:
        if classic_ok:return await r.fulfill(status=200,body=b'\x89PNG'+b'0'*2000,content_type='image/png')
        return await r.fulfill(status=400,body='<?xml version="1.0"?><errorResponse description="Invalid request: key %s not allowed for flow" errorCode="400"/>'%KEY,content_type='text/xml')
      if 'api.tomtom.com/maps/orbis/traffic/tile/flow' in u:return await r.fulfill(status=200,body=b'\x89PNG'+b'0'*2000,content_type='image/png')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(init))
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('tr-diag').click()");await pg.wait_for_timeout(1500)
    t=await pg.evaluate("document.getElementById('tr-out').textContent")
    o=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).ttOrbis||false")
    await b.close();return t,o,errs
async def main():
  async with async_playwright() as p:
    t,o,e=await run(p,{'ttKey':KEY,'trLv':2},False)
    print('OK reason' if '理由：' in t and 'not allowed' in t else 'NG reason')
    print('OK nokey' if KEY not in t and 'secret' not in t else 'NG keyleak')
    print('OK nohead' if 'ABCD' not in t and 'm1kz' not in t and '先頭' not in t and '末尾' not in t else 'NG head')   # 第040号：キーの一部分も出さない
    print('OK toOrbis' if o is True else 'NG toOrbis')
    print('OK lvnote' if '渋滞だけ' in t else 'NG lvnote')
    t2,o2,e2=await run(p,{'ttKey':KEY,'ttOrbis':True},True)
    print('OK back' if o2 is False else 'NG back')
    print('ERR',(e+e2)[:2])
asyncio.run(main())
