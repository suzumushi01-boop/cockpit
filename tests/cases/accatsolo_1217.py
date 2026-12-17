import os,asyncio
# 2026-12-17 総司令「全て読み上げないボックス」「報道ヘリだけ、とかを選びたい」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=pg.evaluate
    await J("document.getElementById('b-accat').click()")
    await J("document.querySelector('[data-solo=newsh]').click()")
    r=await J("[...document.querySelectorAll('#accat-list input')].filter(i=>i.checked).map(i=>i.dataset.cat).join(',')")
    print('OK soloNews' if r=='newsh' else 'NG soloNews %s'%r)
    await J("document.getElementById('accat-none').click()")
    n=await J("[...document.querySelectorAll('#accat-list input')].filter(i=>i.checked).length")
    print('OK none' if n==0 else 'NG none %s'%n)
    await J("document.getElementById('accat-all').click()")
    a=await J("[...document.querySelectorAll('#accat-list input')].every(i=>i.checked)")
    print('OK all' if a else 'NG all')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
