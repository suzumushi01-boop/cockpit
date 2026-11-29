import os
import json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
F={'etag':None,'body':None};LOG=[]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if '/_test/' in u:
        LOG.append((m,u.split('_test/')[1][-50:]))
        if m=='PUT':
          im=r.request.headers.get('if-match')
          if 'conflictBehavior=fail' in u and F['etag']:return await r.fulfill(status=409,body='{}')
          if im and im!=F['etag']:return await r.fulfill(status=412,body='{}')
          F['etag']='"E%d"'%(len(LOG));F['body']=r.request.post_data;return await r.fulfill(status=201,body=json.dumps({"eTag":F['etag']}),content_type='application/json')
        return await r.fulfill(body=F['body'] or '{}',content_type='application/json')
      if 'graph.microsoft.com' in u:return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(1500)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})")
    await pg.evaluate("document.getElementById('wx-guard').click();document.getElementById('wx-guard').click()");await pg.wait_for_timeout(1500)
    print(await pg.evaluate("document.getElementById('wx-gst').textContent"));print(LOG);print('ERR',errs[:3]);await b.close()
asyncio.run(main())
