import os,asyncio,json
# 2026-12-16 総司令「お気に入りの案内ボタンを押しても動かない」：専用の画面からも 案内・編集・削除・種類の絞り込みが効く
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402})
    await ctx.add_init_script("localStorage.setItem('cockpitnav-favs',JSON.stringify([{id:1,name:'飯山満',lat:35.70,lon:140.00,cat:0},{id:2,name:'東船橋駅',lat:35.69,lon:140.01,cat:9}]))")
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'router.project-osrm.org' in u:return await r.fulfill(body=json.dumps({"code":"Ok","routes":[{"distance":3000,"duration":400,"geometry":{"coordinates":[[139.99,35.69],[140.0,35.7]]},"legs":[{"steps":[{"maneuver":{"type":"arrive","modifier":"","location":[140.0,35.7]},"name":"","distance":0,"duration":0,"geometry":{"coordinates":[[140.0,35.7],[140.0,35.7]]}}],"distance":3000,"duration":400}]}]}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.69,longitude:139.99,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("__qa.favOpen()");await pg.wait_for_timeout(300)
    n=await pg.evaluate("document.querySelectorAll('#sh-fav [data-fgo]').length")
    await pg.evaluate("document.querySelector('#sh-fav [data-fed]').click()");await pg.wait_for_timeout(200);ed=await pg.evaluate("!!document.querySelector('#sh-fav [data-fname]')")
    await pg.evaluate("document.querySelector('#sh-fav [data-fgo]').click()");await pg.wait_for_timeout(1500)
    r=await pg.evaluate("[document.getElementById('sh-fav').hidden,document.getElementById('sh-dest').hidden].join(',')")
    print('OK favGo' if n>=1 and ed and r=='true,true' else 'NG favGo %s %s %s'%(n,ed,r))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
