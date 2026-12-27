import os,asyncio,json
# 2026-12-28 総司令「左の地図の文字が、いつも普通に見えるように文字を回転させて」：点の文字は画面合わせ・角度なし、道に沿う文字はそのまま
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
STY={"version":8,"sources":{},"layers":[
 {"id":"place","type":"symbol","layout":{"text-field":["get","name"],"text-rotation-alignment":"map","text-rotate":["get","vt_angle"]}},
 {"id":"road","type":"symbol","layout":{"text-field":["get","name"],"symbol-placement":"line","text-rotation-alignment":"map"}},
 {"id":"arrow","type":"symbol","layout":{"icon-image":"a","icon-rotate":["get","vt_angle"],"icon-rotation-alignment":"map"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if u=='https://example.test/style.json':return await r.fulfill(body=json.dumps(STY),content_type='application/json',headers={'access-control-allow-origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    L=await E("(async()=>{const s=await __qa.vstyle({n:'試験',vs:'https://example.test/style.json'});return s.layers.map(l=>l.layout)})()")
    ok=L[0].get('text-rotation-alignment')=='viewport' and 'text-rotate' not in L[0] and L[1].get('text-rotation-alignment')=='map' and L[2].get('icon-rotation-alignment')=='map' and 'icon-rotate' in L[2]
    print('OK labelUpright' if ok else 'NG labelUpright %s'%L)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
