import os,asyncio
# 2026-12-27 総司令「地図に表示するお気に入りポイントは、ジャンルと★の数でフィルタできるようにしてほしい」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("""(()=>{const F=__qa.favsQ();F.length=0;[['ラーメン 津田沼',35.69,140.02],['永楽',35.701,139.981],['エコ・ピア薬円台店',35.72,140.05],['あおば食堂',35.75,140.10]].forEach((x,i)=>F.push({id:'q'+i,name:x[0],lat:x[1],lon:x[2],cat:[4,4,3,8][i],star:[0,2,3,1][i]}));__qa.favOpen();__qa.fmDraw();__qa.drawFav()})()""")
    N="document.querySelectorAll('#map .favm').length"
    n0=await E(N)
    await E("document.getElementById('f-map').open=true;document.querySelector('#f-map-c [data-fmc=\"4\"]').click()");n1=await E(N);h=await E("__qa.pref().favMapHide")
    await E("document.querySelector('#f-map-st [data-fms=\"2\"]').click()");n2=await E(N);sm=await E("document.getElementById('f-map-s').textContent")
    await E("document.querySelector('#f-map-c [data-fmall=\"on\"]').click()");n3=await E(N)
    await E("document.querySelector('#f-map-st [data-fms=\"0\"]').click()");n4=await E(N);L=await E("document.querySelectorAll('#f-list .trip').length")
    print('OK mapFilter' if (n0,n1,n2,n3,n4)==(4,2,1,2,4) and h==[4] and '★★以上' in sm and L==4 else 'NG mapFilter %s %s %s %s'%((n0,n1,n2,n3,n4),h,sm,L))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
