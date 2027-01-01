import os,asyncio
# 2027-01-01 総司令「地図上のアイコンは縦1・縦2・横1・横2画面それぞれ独立して記憶」：位置と表示・非表示を4通りで入れ替える
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    r=await pg.evaluate("__qa.layQ()")
    a,b2,c,tt,c2,t2=r
    print('OK swap' if a[0]=='l1' and b2==['p2',0.1,'favq'] and c==['l1',0.7,'b-sat'] else 'NG swap %s'%r)
    print('OK trainHide' if tt==[True,True,True] and c2 is False and t2 is False else 'NG trainHide %s'%r)
    d=await pg.evaluate("__qa.icoDevQ()")
    print('OK icoDev' if d[0]>=1 and 'いまは' in d[1] and d[2] else 'NG icoDev %s'%d)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
