import os,asyncio
# 2026-12-23 総司令「右上の縮尺のボタンが上下に張り付いてしまう」：🚧で動かした縮尺ボタンが、少したつと上か下に飛ばない
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    R="(()=>{const e=document.getElementById('zbx-big'),r=e.getBoundingClientRect(),p=e.offsetParent.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),Math.round(p.top),Math.round(p.height)]})()"
    await E("document.body.classList.add('mvedit')")
    res=[]
    for ty in [150,175,160]:   # 12/29 端から64pxより内側の置き場所（端の近くは吸い付く：mvalign_1229）
      x,y,w,h,pt,ph=await E(R)
      await pg.mouse.move(x+w/2,y+10);await pg.mouse.down();await pg.mouse.move(x+w/2+5,y+30,steps=3);await pg.mouse.move(250,ty,steps=8);await pg.mouse.up()
      await pg.wait_for_timeout(1600)   # 位置合わせ（0.7秒ごと）が2回以上動いたあと
      x2,y2,*_=await E(R);res.append(abs(y2-(ty-10))<=3)
    print('OK stays' if all(res) else 'NG stays %s'%res)
    await E("document.body.classList.remove('mvedit')");await pg.reload();await pg.wait_for_timeout(900);await E("document.getElementById('go').click()");await pg.wait_for_timeout(1600)
    x3,y3,*_=await E(R)
    print('OK kept' if abs(y3-150)<=3 else 'NG kept %s'%y3)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
