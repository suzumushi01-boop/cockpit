import os,asyncio
# 2026-12-18 総司令「NORTH UPのときは無くてもいい。そうでないときは丸い方向板をオンオフ」「水槽モードでは現在地に小さな青い矢印」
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
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    J=pg.evaluate;vis="getComputedStyle(document.getElementById('rose')).display"
    t=[]
    for _ in range(3):
      await J("document.getElementById('b-rose').click()");t.append(await J("document.getElementById('b-rose').textContent"))
    print('OK roseCycle' if t==['方向板（大） HDG UPのときだけ','方向板（大） OFF','方向板（大） ON'] else 'NG roseCycle %s'%t)
    await J("document.getElementById('b-rose').click()")   # HDG UPのときだけ
    up=await J("document.getElementById('b-up').textContent")
    a=await J(vis);await J("document.getElementById('b-up').click()");await pg.wait_for_timeout(200);c=await J(vis)
    # 最初は HDG UP（ボタンは「HDG UP」表示＝今の向き）。切り替えでもう一方に
    ok=(a,c) in [('block','none'),('none','block')]
    print('OK roseHup' if ok else 'NG roseHup %s %s %s'%(up,a,c))
    await J("document.getElementById('b-aqua').click()");await pg.wait_for_timeout(500)
    m=await J("(e=>[getComputedStyle(e).display,Math.round(e.getBoundingClientRect().width)])(document.getElementById('aqme'))")
    print('OK aquaArrow' if m[0]=='block' and m[1]>=20 else 'NG aquaArrow %s'%m)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
