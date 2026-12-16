import os,asyncio
# 2026-12-17 総司令「受信状況のボタンが長過ぎて右のボタンが押せない」「飛行機の字幕は下の地図でもオンオフ。上の地図では埋もれる」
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
    await pg.evaluate("document.querySelector('.tabs [data-pg=u2]')&&document.querySelector('.tabs [data-pg=u2]').click()")
    await pg.evaluate("document.querySelector('[data-wx=ac]').classList.contains('on')||document.querySelector('[data-wx=ac]').click()");await pg.wait_for_timeout(3500)
    w=await pg.evaluate("(e=>[e.textContent.length,e.getBoundingClientRect().width,(e.dataset.full||'').length])(document.querySelector('[data-mk=\"#b-acst\"]')||document.getElementById('b-acst'))")
    print('OK acstShort' if w[0]<=30 and w[1]<=245 else 'NG acstShort %s'%w)
    s=await pg.evaluate("(()=>{const b=document.getElementById('b-acsubw'),o=[];for(let i=0;i<3;i++){b.click();o.push(b.textContent)}return o.join('|')})()")
    print('OK subwCycle' if s=='字幕の場所 下の地図|字幕の場所 両方|字幕の場所 上の地図' else 'NG subwCycle %s'%s)
    await pg.evaluate("document.getElementById('b-acsubw').click()")   # 下の地図
    await pg.evaluate("document.getElementById('msg').textContent=''");await pg.evaluate("__qa.acOutT('全日空 84便、テスト')")
    r=await pg.evaluate("[(e=>e&&!e.hidden&&e.textContent)(document.getElementById('msub')),document.getElementById('msg').textContent].join(';')")
    print('OK subMini' if r.startswith('✈ 全日空 84便') and 'テスト' not in r.split(';')[1] else 'NG subMini %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
