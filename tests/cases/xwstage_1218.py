import os,asyncio,json
# 2026-12-18 総司令「信号のない横断歩道と出ても信号のある交差点だった（2回）」「200m・100m・50m手前でアナウンス」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 北へ進む。A：信号なし（北へ約220m）。B：信号のある交差点の横断歩道（「信号あり」の書き込みなし・すぐ横に信号機）
EL={"elements":[{"type":"node","id":1,"lat":35.69600,"lon":139.98310,"tags":{"highway":"crossing","crossing":"uncontrolled"}},
 {"type":"node","id":2,"lat":35.69300,"lon":139.98500,"tags":{"highway":"crossing","crossing":"marked"}},
 {"type":"node","id":3,"lat":35.69310,"lon":139.98510,"tags":{"highway":"traffic_signals"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'traffic_signals' in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("__qa.xwLoad(true)");await pg.wait_for_timeout(800)
    pts=await pg.evaluate("Object.values(__qa.xwC.c).flatMap(e=>e.p).map(p=>p[2])")
    print('OK sigNear' if pts==[1] else 'NG sigNear %s'%pts)
    out=[]
    for la in [35.6942,35.6943,35.6951,35.6952,35.6956,35.6957,35.6958]:
      r=await pg.evaluate("(la)=>{const st=__qa.stQ;st.spd=40;st.trk=0;st.lat=la;st.lon=139.9831;st.gps=true;__qa.xwC.last=0;window.__vLog=[];const m=__qa.xwCheck();return [m,__vLog.filter(x=>x.startsWith('ja:')).join('|')]}",la)
      out.append(r)
    ms=[x[0] for x in out]
    print('OK stages' if ms==[None,None,100,None,None,None,None] and '100メートル' in out[2][1] and '歩行者に注意' in out[2][1] else 'NG stages %s'%out)
    # 近くで初めて気づいたら、遠い段は飛ばして近い段だけ
    r=await pg.evaluate("()=>{__qa.xwC.said={};const st=__qa.stQ;st.lat=35.6952;__qa.xwC.last=0;const a=__qa.xwCheck();__qa.xwC.last=0;const b=__qa.xwCheck();return [a,b]}")
    print('OK skipFar' if r==[100,None] else 'NG skipFar %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
