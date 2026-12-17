import os,asyncio,json
# 2026-12-15 総司令「空は独立したタブ。詳細・普通・最小、読み上げる種類、字幕、飛行場情報へ簡単に」「飛行機が見えなくなった」→ 取得状況を📡に
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"src":"api.adsb.lol","ac":[{"hex":"86d1a2","flight":"JAL123  ","r":"JA8123","t":"B738","alt_baro":5000,"gs":250,"track":180,"lat":35.60,"lon":139.75},
 {"hex":"86d1a3","flight":"ANA45 ","r":"JA222A","t":"A321","alt_baro":30000,"gs":400,"track":90,"lat":35.65,"lon":139.78}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:return await r.fulfill(body=json.dumps(AC),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.63,longitude:139.74,accuracy:5,altitude:37,speed:0,heading:0}})")
    await pg.evaluate("document.getElementById('mn-classic').click()");await pg.wait_for_timeout(200)   # 前の並びで確かめる
    vis=await pg.evaluate("[...document.querySelectorAll('.tabs button')].filter(b=>b.offsetParent).map(b=>b.textContent).join(',')")
    await pg.evaluate("document.querySelector('.tabs [data-pg=sky]').click()");await pg.wait_for_timeout(2500);pgon=await pg.evaluate("document.querySelector('.pg.on').dataset.p")
    sk=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=sky] button')].filter(b=>b.offsetParent!==null||getComputedStyle(b).display!=='none').map(b=>b.textContent).join('|')")
    print('OK skyTab2' if vis.startswith('クルマ,空,') and pgon=='sky' and all(k in sk for k in ['声 詳細','声 普通','声 最小','読み上げる種類','字幕','空港の発着']) else 'NG skyTab2 %s %s %s'%(vis,pgon,sk))
    await pg.click('[data-acvs=detail]');v=await pg.evaluate("document.querySelector('[data-acvs=detail]').classList.contains('on')&&!document.querySelector('[data-acvs=normal]').classList.contains('on')")
    print('OK acvDirect' if v else 'NG acvDirect')
    if not await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').classList.contains('on')"):await pg.click('.pg[data-p=sky] [data-wx=ac]')
    await pg.click('#b-acst');await pg.wait_for_timeout(3500);t=await pg.evaluate("(e=>e.dataset.full||e.textContent)(document.getElementById('b-acst'))")
    print('OK acStatus' if '2機を取得' in t and '範囲に2機' in t else 'NG acStatus %s'%t)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
