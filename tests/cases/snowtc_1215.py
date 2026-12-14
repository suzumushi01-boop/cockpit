import os,asyncio,json
# 2026-12-15 総司令「ライバルの便利な地図（積雪・台風）を取り込む」：気象庁の解析積雪深を重ねる・台風の位置と予報円・暴風域を描く
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TT=[{"basetime":"20261214170000","validtime":"20261214170000","elements":["snowd","snowf03h"]},{"basetime":"20261214180000","validtime":"20261214180000","elements":["snowd"]},{"basetime":"20261214180000","validtime":"20261214210000","elements":["snowd"]}]
TC=[{"tropicalCyclone":"TC2630","typhoonNumber":"2628","category":"TY","issue":"2026-12-15T03:00:00+09:00"}]
FC=[{"part":"title","issue":{"JST":"2026-12-15T03:00:00+09:00"}},
 {"part":{"jp":"実況","en":"Analysis"},"advancedHours":0,"center":[20.0,135.0],"track":{"typhoon":[[18.0,137.0],[19.0,136.0],[20.0,135.0]]},"stormWarningArea":{"arc":[[[20.0,135.0],185200,[0.0,360.0]]]},"galeWarningArea":{"center":[20.0,135.0],"radius":555600}},
 {"part":{"jp":"予報","en":"Forecast"},"advancedHours":24,"probabilityCircle":{"center":[23.0,133.0],"radius":120000},"stormWarningArea":{"arc":[[[23.0,133.0],300000,[0.0,360.0]]]}}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;J=lambda o:r.fulfill(body=json.dumps(o),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'snow/targetTimes.json' in u:return await J(TT)
      if 'typhoon/data/targetTc.json' in u:return await J(TC)
      if 'TC2630/forecast.json' in u:return await J(FC)
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("document.getElementById('b-snow').click()");await pg.wait_for_timeout(600)
    u=await pg.evaluate("__qa.snowU()");t=await pg.evaluate("document.getElementById('b-snow').textContent")
    print('OK snow' if u and '20261214180000/none/20261214180000/surf/snowd' in u and t=='積雪 ON・03:00' else 'NG snow %s %s'%(u,t))
    await pg.evaluate("document.getElementById('b-tc').click()");await pg.wait_for_timeout(600)
    n=await pg.evaluate("__qa.tcN()");lab=await pg.evaluate("[...document.querySelectorAll('.tcm')].map(e=>e.textContent).join('|')");t=await pg.evaluate("document.getElementById('b-tc').textContent")
    print('OK typhoon' if n>=6 and '台風28号' in lab and t=='台風 ON・1' else 'NG typhoon %s %s %s'%(n,lab,t))
    await pg.evaluate("document.getElementById('b-tc').click()");await pg.wait_for_timeout(200)
    print('OK tcOff' if await pg.evaluate("__qa.tcN()")==0 else 'NG tcOff')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
