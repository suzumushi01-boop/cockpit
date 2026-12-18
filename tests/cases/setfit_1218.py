# 2026-12-18 総司令「横向きだと設定の画面が見えない。縦でもダメ」：設定の上の部屋ボタンが固定されず、中身が十分見えること
import os,asyncio,sys
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  ok=True
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    for vw in [(402,770),(874,330)]:
      pg=await (await b.new_context(viewport={'width':vw[0],'height':vw[1]})).new_page()
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
      await pg.evaluate("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(300)
      await pg.evaluate("(document.getElementById('b-set')||document.querySelector('[data-mk=\"#b-set\"]')).click()");await pg.wait_for_timeout(200)
      await pg.evaluate("document.querySelector('#set-rooms [data-room=snd]').click()");await pg.wait_for_timeout(300)
      r=await pg.evaluate("""(()=>{const sh=document.querySelector('#sh-set .shin'),T=document.getElementById('set-top');const st=getComputedStyle(T).position;
        const tr=T.getBoundingClientRect(),sr=sh.getBoundingClientRect();return {st,cover:Math.max(0,Math.min(tr.bottom,sr.bottom)-Math.max(tr.top,sr.top)),h:sr.height}})()""")
      print(vw,r)
      if r['h']<100 or r['st']=='sticky' or r['cover']>r['h']*0.5: ok=False
    await b.close()
  print('PASS' if ok else 'FAIL');sys.exit(0 if ok else 1)
asyncio.run(main())
