import os,asyncio
# 2026-12-27 総司令「目的地を決める前に、その場所の地図に飛んで、確認してから確定したい」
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
    await E("(()=>{const f=__qa.favsQ().find(x=>x.name==='あおば食堂');document.querySelector('[data-fmap=\"'+f.id+'\"]').click()})()")
    await pg.wait_for_timeout(300)
    a=await E("(()=>{const c=__qa.mapQ?__qa.mapQ().getCenter():null;const P=document.getElementById('pin');return{fav:document.getElementById('sh-fav').hidden,pin:!P.hidden,t:P.querySelector('.pt')&&P.querySelector('.pt').textContent,go:!!document.getElementById('pin-go'),back:!!document.getElementById('pin-list')}})()")
    await pg.screenshot(path='/tmp/w/pinlook.png')
    await pg.wait_for_timeout(500)
    more=await E("(async()=>{await new Promise(r=>setTimeout(r,100));const n=document.querySelectorAll('#pin button').length;document.getElementById('pin-more').click();await new Promise(r=>setTimeout(r,600));return n===4&&!!document.getElementById('pin-rpb')})()")
    await pg.wait_for_timeout(500)
    await E("document.getElementById('pin-list').click()");r=await E("({fav:!document.getElementById('sh-fav').hidden,pin:document.getElementById('pin').hidden})")
    await E("document.getElementById('sh-fav').hidden=true;__qa.pinLook({name:'テスト店',lat:35.71,lon:140.0,addr:'千葉県'},'sh-dest')");await pg.wait_for_timeout(500)
    await E("document.getElementById('pin-list').click()");r2=await E("({dest:!document.getElementById('sh-dest').hidden})")
    print('OK mapLook' if more and a['fav'] and a['pin'] and a['t']=='あおば食堂' and a['go'] and a['back'] and r['fav'] and r['pin'] and r2['dest'] else 'NG mapLook %s %s %s'%(a,r,r2))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
