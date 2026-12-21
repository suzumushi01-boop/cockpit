import os,asyncio,json
# 2026-12-21 総司令「鉄道モードは、簡略化された路線図モードにも切り替えることができ、駅をタップすると周辺地図に飛ぶように」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 東西にのびる路線（way 10）と、ばらばらの順番で並んだ駅4つ＋線から遠い駅1つ
EL={"elements":[
 {"type":"relation","id":1,"tags":{"name":"テスト線","route":"train"},"members":[{"type":"way","ref":10}]},
 {"type":"node","id":101,"lat":35.700,"lon":139.990,"tags":{"name":"丙駅"}},
 {"type":"node","id":102,"lat":35.700,"lon":139.950,"tags":{"name":"甲駅"}},
 {"type":"node","id":103,"lat":35.700,"lon":140.010,"tags":{"name":"丁駅"}},
 {"type":"node","id":104,"lat":35.700,"lon":139.970,"tags":{"name":"乙駅"}},
 {"type":"node","id":105,"lat":35.720,"lon":139.970,"tags":{"name":"遠い駅"}},
 {"type":"way","id":10,"geometry":[{"lat":35.700,"lon":139.940},{"lat":35.700,"lon":139.960},{"lat":35.700,"lon":139.980},{"lat":35.700,"lon":140.000},{"lat":35.700,"lon":140.020}]},
 {"type":"way","id":10},{"type":"relation","id":1}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.7003,longitude:139.9702,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("j=>__qa.setRlD(__qa.rlParse(j))",EL)
    await E("document.getElementById('b-rlsch').click()");await pg.wait_for_timeout(300)
    r=await E("[!document.getElementById('rlsch').hidden,[...document.querySelectorAll('#rls-body .rlst b')].map(x=>x.textContent),document.querySelector('#rls-body .rlst.me b')&&document.querySelector('#rls-body .rlst.me b').textContent,document.getElementById('rls-lines').textContent]")
    names=r[1]
    ok=r[0] and (names==['甲','乙','丙','丁'] or names==['丁','丙','乙','甲']) and r[2]=='乙' and 'テスト線' in r[3]
    print('OK schOrder' if ok else 'NG schOrder %s'%r)
    await E("[...document.querySelectorAll('#rls-body .rlst')].find(x=>x.textContent.includes('丁')).click()");await pg.wait_for_timeout(300)
    r=await E("[document.getElementById('rlsch').hidden,__qa.mapCenter()]")
    print('OK schJump' if r[0] and abs(r[1][0]-35.700)<0.002 and abs(r[1][1]-140.010)<0.002 else 'NG schJump %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
