import os,asyncio
# 2026-12-30 総司令「右の地図はカニ走り。再起動してもだめ」：方位 GYRO でもコンパスのずれを GPS の進む向きで直す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    # 12/30 夜：GYRO でも走っている間（時速15km以上・GPSが新しい）はすぐGPSの進む向き（a=225）。止まったらコンパス＋覚えた差（c）
    r=await E("""(()=>{const S=__qa.stQ;S.src='GYRO';__qa.gpsOk({timestamp:Date.now(),coords:{latitude:36.05,longitude:140.1,accuracy:5,altitude:5,speed:32,heading:225}});
      S.cmpRaw=285;const a=__qa.hdgTarget();for(let i=0;i<400;i++){S.fixAt=Date.now();S.cmpRaw=285;__qa.hdgTarget()}const b=__qa.hdgTarget();
      S.spd=0;S.cmpRaw=300;const c=__qa.hdgTarget();return{a,b,c,off:S.cmpOff}})()""")
    print('OK gyroFix' if abs(r['a']-225)<2 and abs(r['b']-225)<3 and abs(r['c']-240)<3 else 'NG gyroFix %s'%r)
    q=await E("""(()=>{const S=__qa.stQ;S.src='AUTO';let la=36.0,lo=140.0;const out=[];for(let i=0;i<6;i++){la+=0.00012;lo+=0.00025;__qa.gpsOk({timestamp:Date.now()+i*1000,coords:{latitude:la,longitude:lo,accuracy:5,altitude:5,speed:28,heading:330}});out.push(Math.round(S.trk))}return out})()""")
    print('OK courseFix' if all(55<=x<=70 for x in q[1:]) else 'NG courseFix %s'%q)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
