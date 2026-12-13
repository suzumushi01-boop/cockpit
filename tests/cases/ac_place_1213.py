import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-13 総司令「何県何市あたりを飛行中かも読み上げて」：飛行機の真下の市町村（国土地理院）を機種・方向のあとに言う
import json
GSI={'results':{'muniCd':'12204','lv01Nm':'本町一丁目'}}
MUNI="GSI.MUNI_ARRAY={};GSI.MUNI_ARRAY['12204']='12,千葉県,12204,船橋市';"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'mreversegeocoder.gsi.go.jp' in u:return await r.fulfill(body=json.dumps(GSI),content_type='application/json')
      if 'maps.gsi.go.jp/js/muni.js' in u:return await r.fulfill(body=MUNI,content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice'}));window.__sayLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("__qa.setSt({gps:true,lat:35.70,lon:140.00,hdg:0,trk:0})")
    A="{id:'a1',cs:'ASA864',ty:'A332',lat:35.70,lon:140.088,alt:1722,trk:270,gs:540}"
    for _ in range(3):await E("__qa.acTest([%s])"%A);await pg.wait_for_timeout(400)
    L=await E("__sayLog.slice()")
    print('OK acPlace' if L and 'A330-200、3時の方向、約8キロ、千葉県船橋市あたり' in L[0] else 'NG acPlace %s'%L)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
