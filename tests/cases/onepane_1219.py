import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-19 総司令「二画面から一画面に切り替えるのは、いま選択している地図にして欲しい」
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    E=pg.evaluate;W=pg.wait_for_timeout
    one=await E("document.body.classList.contains('one')")
    if one:await E("document.getElementById('b-lay2').click()");await W(500)
    await E("__qa.setBig({z:17,base:'標準'})");await W(200)
    # 小地図を選んで、小地図を航空写真・縮尺10に
    await E("document.querySelector('.tgtb[data-v=mini]').click()");await W(200)
    await E("(()=>{const c=window.__qa.viewCfg('mini');c.base='航空写真';c.z=10})()")
    await E("document.getElementById('b-lay2').click()");await W(700)
    r=await E("[document.body.classList.contains('one'),(c=>[c.z,c.base])(__qa.bigCfg())]")
    print('OK oneFromMini' if r==[True,[10,'航空写真']] else 'NG oneFromMini %s'%r)
    await E("document.getElementById('b-lay2').click()");await W(700)
    r=await E("[document.body.classList.contains('one'),(c=>[c.z,c.base])(__qa.bigCfg())]")
    print('OK backTo2' if r==[False,[17,'標準']] else 'NG backTo2 %s'%r)
    # 大地図を選んでいるときは今まで通り
    await E("document.getElementById('t-big').click()");await W(200)
    await E("(()=>{const c=window.__qa.viewCfg('mini');c.base='地形';c.z=9})()")
    await E("document.getElementById('b-lay2').click()");await W(700)
    r=await E("(c=>[c.z,c.base])(__qa.bigCfg())")
    print('OK oneFromBig' if r==[10,'航空写真'] else 'NG oneFromBig %s'%r)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
