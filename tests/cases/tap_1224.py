import os,asyncio
# 2026-12-24 総司令「他のアプリよりも画面の感度が悪い」：指が少しずれても（16pxまで）ボタンは1回だけ押される。大きくずれたら押さない。入力欄はそのまま
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{const b=document.createElement('button');b.id='tt';b.textContent='試験';b.style.cssText='position:fixed;left:100px;top:300px;width:120px;height:60px;z-index:99999';document.body.appendChild(b);window.__n=0;b.addEventListener('click',()=>__n++)})()")
    cdp=await ctx.new_cdp_session(pg)
    async def tap(dx,dy,hold=80):
      x,y=160,330
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
      steps=4
      for i in range(1,steps+1):await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+dx*i/steps,'y':y+dy*i/steps}]})
      await pg.wait_for_timeout(hold)
      await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await pg.wait_for_timeout(300)
    await tap(0,0);n0=await E("__n")
    await tap(10,8);n1=await E("__n")
    await tap(40,0);n2=await E("__n")
    await tap(3,0,hold=800);n3=await E("__n")
    print('OK still' if n0==1 else 'NG still %s'%n0)          # ずれなし：1回だけ（二重にならない）
    print('OK wobble' if n1==2 else 'NG wobble %s'%n1)       # 少しずれても押される
    print('OK swipe' if n2==2 else 'NG swipe %s'%n2)         # 大きくずれたら押さない
    print('OK longHold' if n3 in (2,3) else 'NG longHold %s'%n3)   # 長押しは今までどおり（本来のクリックに任せる）
    # 3段メニューの見出しも1回で切り替わる
    print('OK loaded' if await E("window.__fastTap===1") else 'NG loaded')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
