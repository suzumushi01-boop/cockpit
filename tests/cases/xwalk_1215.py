import os,asyncio,json
# 2026-12-15 総司令「歩行者信号は表示非表示」「信号のない横断歩道の手前で音声と文字でアラート。オンオフも」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
EL={"elements":[{"type":"node","id":1,"lat":35.69450,"lon":139.98310,"tags":{"highway":"crossing","crossing":"uncontrolled"}},
 {"type":"node","id":2,"lat":35.69300,"lon":139.98310,"tags":{"highway":"crossing","crossing":"marked"}},
 {"type":"node","id":3,"lat":35.69900,"lon":139.98312,"tags":{"highway":"crossing","crossing":"traffic_signals"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'crossing' in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("__qa.xwLoad(true)");await pg.wait_for_timeout(800)
    n=await pg.evaluate("Object.values(__qa.xwC.c).reduce((a,e)=>a+e.p.length,0)")
    print('OK xwLoad' if n==2 else 'NG xwLoad %s'%n)
    await pg.evaluate("window.__vLog=[];const st=__qa.stQ;st.spd=30;st.trk=0;st.lat=35.6940;st.lon=139.9831;st.gps=true;__qa.xwC.last=0")
    m=await pg.evaluate("__qa.xwCheck()");w=await pg.evaluate("[document.getElementById('xwarn').hidden,document.getElementById('xwarn').textContent].join('|')")
    m2=await pg.evaluate("__qa.xwC.last=0;__qa.xwCheck()")
    await pg.evaluate("__qa.stQ.trk=180;__qa.xwC.last=0;__qa.xwC.said={}");m3=await pg.evaluate("__qa.xwCheck()")
    print('OK xwAlert' if m==60 and w.startswith('false|🚸 信号のない横断歩道') and m2 is None and m3 in (None,100) else 'NG xwAlert %s %s %s %s'%(m,w,m2,m3))
    await pg.evaluate("document.getElementById('b-xw').click()");t=await pg.evaluate("document.getElementById('b-xw').textContent")
    await pg.evaluate("__qa.stQ.trk=0;__qa.xwC.last=0;__qa.xwC.said={}");m4=await pg.evaluate("__qa.xwCheck()")
    print('OK xwOff' if t=='横断歩道 注意 OFF' and m4 is None else 'NG xwOff %s %s'%(t,m4))
    t0=await pg.evaluate("document.getElementById('b-sigp').textContent");await pg.evaluate("document.getElementById('b-sigp').click()");t1=await pg.evaluate("document.getElementById('b-sigp').textContent")
    print('OK sigPed' if t0=='歩行者信号 ON' and t1=='歩行者信号 OFF' else 'NG sigPed %s %s'%(t0,t1))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
