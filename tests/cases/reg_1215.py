import os,asyncio,json
# 2026-12-15 総司令「ライバルの規制情報を取り込む」：30km規制・通行止め・大型✕・バスレーン・高さ幅重さ・Uターン禁止を地図に重ねる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
EL={"elements":[
 {"type":"way","tags":{"highway":"residential","maxspeed":"30"},"geometry":[{"lat":35.6941,"lon":139.9831},{"lat":35.6946,"lon":139.9840}]},
 {"type":"way","tags":{"highway":"residential","motor_vehicle":"no"},"geometry":[{"lat":35.6935,"lon":139.9825},{"lat":35.6938,"lon":139.9835}]},
 {"type":"node","lat":35.6943,"lon":139.9828,"tags":{"maxheight":"1.5"}},
 {"type":"relation","tags":{"type":"restriction","restriction":"no_u_turn"},"members":[{"type":"node","role":"via","lat":35.6939,"lon":139.9833}]}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    qs=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'maxheight' in u:
        qs.append(u);return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}});__qa.poiMap().setZoom(17,{animate:false})");await pg.wait_for_timeout(500)
    t0=await pg.evaluate("document.getElementById('b-reg').textContent")
    await pg.evaluate("document.getElementById('b-reg').click()");await pg.wait_for_timeout(1500)
    n=await pg.evaluate("__qa.regN()");labs=await pg.evaluate("[...document.querySelectorAll('.regm')].map(e=>e.className+':'+e.textContent).join('|')")
    from urllib.parse import unquote
    ql=len(unquote(qs[0].split('data=')[1])) if qs else 0
    print('OK regDraw' if t0=='規制 OFF' and n>=4 and 'ng' in labs and '高1.5m' in labs and 'U✕' in labs and 0<ql<=1500 else 'NG regDraw %s %s %s %s'%(t0,n,labs,ql))
    await pg.evaluate("document.getElementById('b-reg').click()");await pg.wait_for_timeout(300)
    print('OK regOff' if await pg.evaluate("document.querySelectorAll('.regm').length")==0 else 'NG regOff')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
