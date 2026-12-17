import os,asyncio,json
# 2026-12-18 総司令「捕捉できていないかも」：地図を動かして見ている所の飛行機も取って出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"b1","flight":"ACA65","t":"B789","alt_baro":38000,"gs":480,"track":250,"lat":36.62,"lon":138.20},{"hex":"b2","flight":"JAL516","t":"A359","alt_baro":5000,"gs":250,"track":90,"lat":35.70,"lon":139.99}]}
REQ=[]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:REQ.append(u);return await r.fulfill(body=json.dumps(AC),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({acDR:46,wx:{ac:true}}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(3000)
    n0=await pg.evaluate("[...document.querySelectorAll('#nd .acm')].length")
    # 地図を長野のほうへ動かして広く見る
    await pg.evaluate("__qa.miniMap&&0;(m=>{window.__brw&&0})()")
    await pg.evaluate("(()=>{const m=__qa.poiMap();brwOn();m.setZoom(7,{animate:false});m.panTo([36.3,138.6],{animate:false});m.fire('moveend')})()");await pg.wait_for_timeout(7500)
    last=REQ[-1] if REQ else ''
    import urllib.parse as U;q=dict(U.parse_qsl(U.urlparse(last).query))
    n1=await pg.evaluate("[...document.querySelectorAll('#nd .acm')].length")
    ok=float(q.get('lon',140))<139.6 and int(q.get('nm',0))>60 and n1==2 and n0==1
    print('OK viewFetch' if ok else 'NG viewFetch %s %s %s'%(n0,n1,last))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
