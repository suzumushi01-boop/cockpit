import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-11 総司令：飛行機ラジオの中心を好きな場所に（5か所まで・海外も）。場所ごとに半径・高度の下限/上限。東京にいながら高松空港の近くを読み上げる
TAK={'ac':[{'hex':'t1','flight':'ANA533 ','t':'A321','lat':34.25,'lon':134.05,'alt_baro':1500,'track':200,'gs':250,'baro_rate':-700},
 {'hex':'t2','flight':'JAL479 ','t':'B738','lat':34.30,'lon':134.10,'alt_baro':30000,'track':90,'gs':450},
 {'hex':'t3','flight':'SKY9 ','t':'B738','lat':35.20,'lon':134.05,'alt_baro':5000,'track':90,'gs':450}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if ('lat=34.214' in u or '/34.214/' in u):return await r.fulfill(body=json.dumps(TAK),content_type='application/json')
      if 'workers.dev' in u or 'adsb.lol/v2/point' in u:return await r.fulfill(body='{"ac":[]}',content_type='application/json')
      if 'nominatim' in u and 'search' in u:return await r.fulfill(body=json.dumps([{'lat':'34.2142','lon':'134.0156','name':'高松空港','display_name':'高松空港, 高松市, 香川県'}]),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice',acVoice:'normal'}));window.__sayLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("__qa.setSt({gps:true,lat:35.68,lon:139.76,hdg:0,trk:0})")
    if not await E("[...document.querySelectorAll('[data-wx=\"ac\"]')].some(b=>b.classList.contains('on'))"):await E("document.querySelector('[data-wx=\"ac\"]').click()")
    # 画面から探して追加
    await E("document.getElementById('b-acsp').click()");await E("document.getElementById('acsp-q').value='高松空港'");await E("document.getElementById('acsp-go').click()");await pg.wait_for_timeout(500)
    await E("document.querySelector('.acspr').click()");await pg.wait_for_timeout(300)
    sp=await E("JSON.parse(localStorage.getItem('cockpitnav')).acSpots")
    print('OK added' if sp and len(sp)==1 and sp[0]['name']=='高松空港' else 'NG added %s'%sp)
    # 現在地はオフ（東京にいながら高松だけ）・高度上限 3000m
    await E("document.getElementById('acsp-here').click()")
    await E("(()=>{const i=document.querySelector('.acsp [data-k=amax]');i.value='3000';i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    for _ in range(3):
      await E("__qa.acSpTick()");await pg.wait_for_timeout(600)
    L=await E("__sayLog.slice()");j=' '.join(L)
    print('OK said' if '高松空港の近く' in j and '533' in j else 'NG said %s'%L)
    print('OK altFilter' if '479' not in j else 'NG altFilter %s'%j)
    print('OK radius' if ' 9便' not in j and 'スカイマーク' not in j else 'NG radius %s'%j)
    print('OK dir' if '北東' in j or 'キロ' in j else 'NG dir %s'%j)
    sv=await E("JSON.parse(localStorage.getItem('cockpitnav'))")
    print('OK here' if sv.get('acHere') is False and sv['acSpots'][0]['amax']==3000 else 'NG here %s'%sv.get('acSpots'))
    # 5か所まで
    for i in range(6):await E("__qa.acSpAdd('x%d',%f,%f)"%(i,10+i,20))
    n=await E("JSON.parse(localStorage.getItem('cockpitnav')).acSpots.length")
    print('OK max5' if n==5 else 'NG max5 %s'%n)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
