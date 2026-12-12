import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-13 総司令「起動時のロゴにバージョンも」
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/') and not u.endswith('.png'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(500)
    t=await pg.evaluate("(document.getElementById('startv')||{}).textContent||''")
    import re
    print('OK bootVer' if re.match(r'Ver\. \d{4}\.\d\d\.\d\d \d\d:\d\d$',t) else 'NG bootVer %r'%t)
    sv=await pg.evaluate("document.getElementById('startv').textContent")
    print('OK startVer' if sv==t and await pg.evaluate("!document.getElementById('boot')") else 'NG startVer %r'%sv)
    await pg.wait_for_timeout(2500)
    print('OK bootGone' if await pg.evaluate("!document.getElementById('boot')") else 'NG bootGone')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
