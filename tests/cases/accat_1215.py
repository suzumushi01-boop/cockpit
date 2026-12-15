import os,asyncio
# 2026-12-15 総司令「飛行機の種類が削られた」：設定を開いたまま種類の画面を開いても、設定の下に隠れない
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
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("document.getElementById('b-set').click()");await pg.wait_for_timeout(200)
    await pg.evaluate("document.getElementById('b-accat').click()");await pg.wait_for_timeout(300)
    r=await pg.evaluate("""(()=>{const ls=[...document.querySelectorAll('#accat-list .chk')];const last=ls[ls.length-1];last.scrollIntoView({block:'center'});const q=last.getBoundingClientRect();const e=document.elementFromPoint(q.x+q.width/2,q.y+q.height/2);return [ls.length,!!e&&!!e.closest('#sh-accat'),ls.map(x=>x.textContent).join('|').includes('報道')].join(',')})()""")
    print('OK accatTop' if r=='11,true,true' else 'NG accatTop %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
