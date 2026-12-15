import os,asyncio,json
# 2026-12-15 総司令「信号には交差点名が入るとわかりやすい」：青枠の札で交差点名・同じ名前は1つ・横長の信号の絵も選べる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
EL={"elements":[{"type":"node","id":1,"lat":35.69410,"lon":139.98310,"tags":{"highway":"traffic_signals","name":"飯山満駅前交差点"}},
 {"type":"node","id":2,"lat":35.69415,"lon":139.98325,"tags":{"highway":"traffic_signals","name":"飯山満駅前"}},
 {"type":"node","id":3,"lat":35.69380,"lon":139.98280,"tags":{"highway":"traffic_signals"}},
 {"type":"node","id":4,"lat":35.69395,"lon":139.98300,"tags":{"highway":"crossing","crossing":"traffic_signals","name":"歩道"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'traffic_signals' in u and 'crossing%22%5D%5B%22crossing%22!%3D' not in u and 'maxheight' not in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}});__qa.poiMap().setZoom(17,{animate:false})");await pg.wait_for_timeout(400)
    if not await pg.evaluate("document.getElementById('b-sig').classList.contains('on')"):await pg.evaluate("document.getElementById('b-sig').click()")
    await pg.evaluate("__qa.sigLoadT(true)");await pg.wait_for_timeout(1500)
    labs=await pg.evaluate("[...document.querySelectorAll('#nd .sgnm')].map(e=>e.textContent).join('|')")
    print('OK sgName' if labs=='飯山満駅前' else 'NG sgName %r'%labs)
    await pg.screenshot(path='/tmp/sgn1.png')
    await pg.evaluate("document.getElementById('b-sgst').click()");await pg.wait_for_timeout(200)
    c=await pg.evaluate("document.querySelectorAll('#nd .sgcap').length")
    await pg.screenshot(path='/tmp/sgn2.png')
    await pg.evaluate("document.getElementById('b-sgnm').click()");await pg.wait_for_timeout(200)
    n=await pg.evaluate("document.querySelectorAll('#nd .sgnm').length")
    print('OK sgStyle' if c==3 and n==0 else 'NG sgStyle %s %s'%(c,n))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
