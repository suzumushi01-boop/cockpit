import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-12 総司令：今いる場所の住所・走っている道路名を表示（ON/OFF）、この先の車線減少・右折専用レーンを手前で知らせる
GSI={'results':{'muniCd':'12204','lv01Nm':'本町一丁目'}}
MUNI="GSI.MUNI_ARRAY={};GSI.MUNI_ARRAY['12204']='12,千葉県,12204,船橋市';"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));U=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'mreversegeocoder.gsi.go.jp' in u:U.append(u);return await r.fulfill(body=json.dumps(GSI),content_type='application/json')
      if 'traffic_signals' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json')
      if 'maps.gsi.go.jp/js/muni.js' in u:return await r.fulfill(body=MUNI,content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70003,longitude:139.98507,accuracy:5,altitude:5,speed:12,heading:0}});__qa.setSt({trk:0,hdg:0,spd:43})")
    await pg.wait_for_timeout(5000)
    a=await E("document.getElementById('rinfo').textContent")
    print('OK addr' if '千葉県船橋市本町一丁目' in a and U and 'lat=35.7000&lon=139.9851' in U[0] else 'NG addr %s %s'%(a,U[:1]))
    n=await E("[__qa.riName({highway:'trunk',ref:'14',name:'千葉街道'}),__qa.riName({highway:'primary',ref:'8'}),__qa.riName({highway:'residential',name:'本町通り'}),__qa.riLanes({lanes:'4'}),__qa.riLanes({lanes:'2',oneway:'yes'})]")
    print('OK name' if n==['国道14号（千葉街道）','県道8号','本町通り',2,2] else 'NG name %s'%n)
    # 北向きに走行中：今の道は片側3車線、300m先で2車線に・400m先に右折専用レーン
    await E("__qa.setSt({trk:0,hdg:0,spd:0})")   # 12/12：止まっていても知らせる（停車中に見るため）
    l=await E("""(()=>{window.__vLog=[];const g=(a,b)=>[[a,139.985],[b,139.985]];__qa.riSet([{id:1,t:{highway:'trunk',ref:'14',name:'千葉街道',lanes:'3',oneway:'yes'},g:g(35.6990,35.7015)},{id:2,t:{highway:'trunk',ref:'14',name:'千葉街道',lanes:'2',oneway:'yes'},g:g(35.7027,35.7033)},{id:3,t:{highway:'trunk',ref:'14',name:'千葉街道',lanes:'3',oneway:'yes','turn:lanes':'through|through|right'},g:g(35.7035,35.7040)}]);__qa.riNow();const a=__vLog.slice();__qa.riNow();return{a,b:__vLog.length,road:document.getElementById('rinfo').textContent}})()""")
    ok='国道14号（千葉街道）' in l['road'] and '車線減少（3→2）' in l['road'] and '右折専用レーン' in l['road'] and any('車線が減ります' in x for x in l['a']) and any('右折専用レーン' in x for x in l['a']) and l['b']==len(l['a'])
    print('OK lane' if ok else 'NG lane %s'%l)
    o=await E("(()=>{const B=['b-addr','b-road','b-lane'];B.forEach(i=>document.getElementById(i).click());const r=document.getElementById('rinfo').hidden;B.forEach(i=>document.getElementById(i).click());return r})()")
    print('OK toggle' if o else 'NG toggle')
    # 12/13：地図を動かしたら方向板の真ん中（🎯）の住所
    n0=len(U);await E("__qa.poiMap().setZoom(17,{animate:false})");await pg.wait_for_timeout(300);await E("__qa.brwOn();__qa.poiMap().panTo([35.7200,139.9600],{animate:false})");await pg.wait_for_timeout(2500)
    a2=await E("document.getElementById('rinfo').textContent");ic=await E("getComputedStyle(document.getElementById('nctr')).display")
    print('OK brwAddr' if len(U)>n0 and any('lat=35.7200&lon=139.9600' in x for x in U[n0:]) and '🎯' in a2 and ic!='none' else 'NG brwAddr %s %s %s'%(a2,U[n0:],ic))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
