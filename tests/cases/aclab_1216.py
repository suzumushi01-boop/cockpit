import os,asyncio,json
# 2026-12-16 総司令「2画面のときは飛行機の情報の字を小さく」「広い縮尺でも小さめの字で（線の先に文字）」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"86d1a2","flight":"JAL516  ","r":"JA8123","t":"A359","alt_baro":7000,"gs":270,"track":180,"lat":35.50,"lon":140.10},
 {"hex":"86d1a3","flight":"SKY723 ","r":"JA73NA","t":"B738","alt_baro":4000,"gs":240,"track":90,"lat":35.80,"lon":139.70}]}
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
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("document.querySelector('.tabs [data-pg=sky]').click()")
    if not await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').classList.contains('on')"):await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').click()")
    await pg.evaluate("__qa.poiMap().setZoom(9,{animate:false})");await pg.evaluate("document.getElementById('b-acst').click()");await pg.wait_for_timeout(3500)
    r=await pg.evaluate("(()=>{const ls=[...document.querySelectorAll('#nd .acm.sm:not(.nol) span')];return [ls.length,ls.map(e=>e.textContent).join('|'),ls[0]?getComputedStyle(ls[0]).display:'',getComputedStyle(__qa.poiMap().getContainer()).getPropertyValue('--acfs')].join(';')})()")
    det=await pg.evaluate("[...document.querySelectorAll('#nd .acm.sm:not(.nol) span')].map(e=>e.textContent).join('|')")
    print('OK acSmDetail' if 'A350' in det and 'km/h' in det else 'NG acSmDetail %s'%det)   # 2026-12-16 総司令「詳しいままにして」：広い縮尺でも初めは詳しく
    await pg.evaluate("document.getElementById('b-acsm').click()");await pg.wait_for_timeout(300)
    r=await pg.evaluate("(()=>{const ls=[...document.querySelectorAll('#nd .acm.sm:not(.nol) span')];return [ls.length,ls.map(e=>e.textContent).join('|'),ls[0]?getComputedStyle(ls[0]).display:'',getComputedStyle(__qa.poiMap().getContainer()).getPropertyValue('--acfs')].join(';')})()")
    await pg.screenshot(path='/tmp/aclab.png')
    print('OK acSmallLabel' if r.startswith('2;') and 'JAL516' in r and '2,134' in r and '日本航空' not in r and ';block;' in r and r.split(';')[-1].strip()=='0.82' else 'NG acSmallLabel %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
