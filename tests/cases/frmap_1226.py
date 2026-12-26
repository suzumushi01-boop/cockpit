import os,asyncio,json
# 2026-12-26 総司令「フライトレコーダーに地図を表示しよう。いつものメニューで地図を選べるように。起点と終点の住所を表示」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    tiles=[];rv=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'LonLatToAddress' in u:rv.append(u);return await r.fulfill(body=json.dumps({'results':{'muniCd':'12204','lv01Nm':'飯山満町二丁目' if len(rv)==1 else '米ケ崎町'}}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'seamlessphoto' in u or 'tile.openstreetmap.org' in u:tiles.append(u)
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("window.__T={start:Date.now()-600000,rec:[[0,10,5,0,0,35.700,139.980],[60,20,6,0.1,0,35.705,139.985],[120,0,6,0,0,35.710,139.990]],gev:[[35.705,139.985,0.4,'b']]};__qa.openFR(window.__T)")
    await pg.wait_for_timeout(1500)
    m=await E("""(()=>{const M=__qa.frGetM();return{lc:!!document.querySelector('#fr-lm.leaflet-container'),bases:document.querySelectorAll('#fr-bases button').length,on:(document.querySelector('#fr-bases button.on')||{}).textContent,
      pins:[...document.querySelectorAll('#fr-lm .frpin')].map(x=>x.textContent).join(''),google:[...document.querySelectorAll('#fr-bases button')].some(x=>/Google|Esri/.test(x.textContent)),z:M.m.getZoom()}})()""")
    print('OK mapShown' if m['lc'] and m['bases']>=8 and m['pins']=='SG' and not m['google'] and m['z']>=12 else 'NG mapShown %s'%m)
    a=await E("document.getElementById('fr-addr').textContent")
    print('OK addr' if '起点' in a and '飯山満町二丁目' in a and '終点' in a and '米ケ崎町' in a and len(rv)==2 and await E("__T.addrS==='飯山満町二丁目'&&__T.addrE==='米ケ崎町'") else 'NG addr %s %s'%(a,len(rv)))
    n0=len(tiles);await E("[...document.querySelectorAll('#fr-bases button')].find(x=>x.textContent==='航空写真').click()");await pg.wait_for_timeout(800)
    b2=await E("[(document.querySelector('#fr-bases button.on')||{}).textContent,JSON.parse(localStorage.getItem('cockpitnav')||'{}').frBase]")
    print('OK baseSwitch' if b2==['航空写真','航空写真'] and any('seamlessphoto' in x for x in tiles[n0:]) else 'NG baseSwitch %s %s'%(b2,tiles[n0:n0+2]))
    await E("const r=document.getElementById('fr-r');r.value=2;r.dispatchEvent(new Event('input'))");d=await E("(()=>{const l=__qa.frGetM().dot.getLatLng();return[l.lat,l.lng]})()")
    print('OK dotMoves' if abs(d[0]-35.71)<1e-6 and abs(d[1]-139.99)<1e-6 else 'NG dotMoves %s'%d)
    await E("__qa.openFR(window.__T)");await pg.wait_for_timeout(500)
    print('OK addrCached' if len(rv)==2 else 'NG addrCached %s'%len(rv))
    # 12/26：走行履歴から開いたら、閉じると一覧に戻る
    await E("__qa.setTrips([Object.assign(window.__T,{rec:[0,1,2,3,4,5,6,7].map(i=>[i*20,10,5,0,0,35.70+i*0.001,139.98+i*0.001]),id:77,end:window.__T.start+120000,dist:900,pts:[[35.70,139.98],[35.71,139.99]]})]);document.getElementById('sh-fr').hidden=true;document.getElementById('b-hist').click()");await pg.wait_for_timeout(300)
    await E("document.querySelector('#hlist button[data-act=play]').click()");await pg.wait_for_timeout(300)
    v1=await E("[document.getElementById('sh-fr').hidden,document.getElementById('sh-hist').hidden]")
    await E("document.querySelector('#sh-fr [data-close]').click()");await pg.wait_for_timeout(200)
    v2=await E("[document.getElementById('sh-fr').hidden,document.getElementById('sh-hist').hidden]")
    print('OK backToList' if v1==[False,True] and v2==[True,False] else 'NG backToList %s %s'%(v1,v2))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
