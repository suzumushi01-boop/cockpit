import os,asyncio,json
# 2026-12-17 総司令「電車の運行情報が入らない」：鉄道comが止まっているときは公共交通オープンデータ（ODPT）の運行情報で出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
RW=[{'owl:sameAs':'odpt.Railway:JR-East.SobuRapid','odpt:railwayTitle':{'ja':'総武快速線'}},{'owl:sameAs':'odpt.Railway:TokyoMetro.Tozai','odpt:railwayTitle':{'ja':'東西線'}}]
TI=[{'odpt:railway':'odpt.Railway:JR-East.SobuRapid','odpt:trainInformationStatus':{'ja':'遅延'},'odpt:trainInformationText':{'ja':'線路内点検の影響で、遅れが出ています。'}},{'odpt:railway':'odpt.Railway:TokyoMetro.Tozai','odpt:trainInformationText':{'ja':'現在、平常どおり運転しています。'}}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.odpt.org' in u and 'odpt:Railway' in u:return await r.fulfill(body=json.dumps(RW),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'api.odpt.org' in u and 'TrainInformation' in u:return await r.fulfill(body=json.dumps(TI),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({odKey:'K',trLines:'総武快速'}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(4000)
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK odSmall' if '遅延 1路線（総武快速線）' in t else 'NG odSmall %s'%t[-200:])
    await pg.evaluate("document.getElementById('trn').click()");await pg.wait_for_timeout(300)
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK odBig' if '総武快速線：' in t and '遅れが出ています' in t and '公共交通オープンデータ' in t and '東西線' not in t else 'NG odBig %s'%t[-300:])
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
