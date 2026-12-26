import os,asyncio,json
# 2026-12-25 総司令「案内のキャンセルも声とボタンで」（元はクルマで1分先のファミリーマートにご案内します。いいですか？→はい→案内開始／いいえ→どうしましょうか→セブンイレブンに行きたい」と追加の7項目
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
NOM=[{"name":"ファミリーマート 遠い店","display_name":"ファミリーマート 遠い店, 船橋市","lat":"35.7300","lon":"139.9900"},{"name":"ファミリーマート テスト店","display_name":"ファミリーマート テスト店, 船橋市, 千葉県","lat":"35.7040","lon":"139.9850"}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    qs=[];S={'osrm':True}
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'nominatim.openstreetmap.org/search' in u:qs.append(u);return await r.fulfill(body=json.dumps(NOM),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'interpreter' in u:return await r.fulfill(body=json.dumps({'elements':[{'type':'node','lat':35.7060,'lon':139.9870,'tags':{'shop':'convenience','name':'セブン-イレブン テスト店','brand':'セブン-イレブン'}}]}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'router.project-osrm.org' in u and S['osrm']:return await r.fulfill(body=json.dumps({'code':'Ok','routes':[{'duration':65,'distance':640,'geometry':{'coordinates':[[139.98,35.70],[139.985,35.704]]},'legs':[{'steps':[],'distance':640,'duration':65}]}]}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'msearch.gsi.go.jp' in u:return await r.fulfill(body='[]',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    V="(a)=>{window.__vLog=[];__qa.onVoice(a,true);return 1}"
    L="__vLog.filter(x=>x.startsWith('ja:')).join('|')"
    G="!!__qa.guide()"
    async def nav():
      await E("__qa.navToQA?0:0");await E("window.navToX=1");await E("(async()=>{await __qa.vConfirm([{name:'ファミリーマート テスト店',lat:35.704,lon:139.985}],0)})()");await pg.wait_for_timeout(600);await E(V,['はい']);await pg.wait_for_timeout(900)
    await nav();g1=await E(G);await pg.wait_for_timeout(900)
    x=await E("(()=>{const b=document.getElementById('gd-x');return{h:b.hidden,w:b.offsetWidth}})()")
    print('OK btnShown' if g1 and not x['h'] and x['w']>=40 else 'NG btnShown %s %s'%(g1,x))
    # 2026-12-26 「設定中」の札が ✕ に重ならない（縦・横、1回押して「中止？」に広がったときも）
    OV="(()=>{const x=document.getElementById('gd-x').getBoundingClientRect(),t=document.querySelector('#nd>.tgtb').getBoundingClientRect();return[x.width>0&&t.width>0,Math.min(x.right,t.right)-Math.max(x.left,t.left)>0&&Math.min(x.bottom,t.bottom)-Math.max(x.top,t.top)>0]})()"
    ov=[]
    for w,h in((390,844),(844,390)):
      await pg.set_viewport_size({'width':w,'height':h});await pg.wait_for_timeout(1500);ov.append(await E(OV))
      await E("(()=>{const b=document.getElementById('gd-x');b.textContent='中止？';b.classList.add('arm');__qa.gdX()})()");ov.append(await E(OV))
      await E("(()=>{const b=document.getElementById('gd-x');b.textContent='✕';b.classList.remove('arm');__qa.gdX()})()")
    await pg.set_viewport_size({'width':390,'height':844});await pg.wait_for_timeout(900)
    # 2026-12-26 案内中、❎（水槽モード）が🎤・🔊・案内の札・✕ に重ならない（縦・横、札の3通りの大きさ）
    AQ="(()=>{const R=i=>document.getElementById(i).getBoundingClientRect(),a=R('b-aqua');return['mic','b-mute','gd','gd-x'].filter(i=>{const r=R(i);return r.width>0&&Math.min(a.right,r.right)-Math.max(a.left,r.left)>0&&Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)>0}).concat(a.width>0?[]:['none'])})()"
    aq=[]
    for w,h in((402,874),(874,402),(375,812),(812,375)):
      await pg.set_viewport_size({'width':w,'height':h});await pg.wait_for_timeout(1300)
      for k in range(3):
        aq.append(await E(AQ));await E("document.getElementById('gd').click()");await pg.wait_for_timeout(1900)
    await pg.set_viewport_size({'width':390,'height':844});await pg.wait_for_timeout(900)
    print('OK aquaClear' if not any(aq) else 'NG aquaClear %s'%aq)
    print('OK btnClear' if all(o==[True,False] for o in ov) else 'NG btnClear %s'%ov)
    await E("document.getElementById('gd-x').click()");a1=await E("[document.getElementById('gd-x').textContent,!!__qa.guide()]")
    await E("document.getElementById('gd-x').click()");await pg.wait_for_timeout(200);a2=await E("[!!__qa.guide(),document.getElementById('undo').hidden,document.getElementById('undo-b').textContent,document.getElementById('gd-x').hidden]")
    print('OK btnTwoTap' if a1==['中止？',True] and a2==[False,False,'再開',True] else 'NG btnTwoTap %s %s'%(a1,a2))
    await E("document.getElementById('undo-b').click()");await pg.wait_for_timeout(900);g2=await E(G)
    print('OK btnResume' if g2 else 'NG btnResume')
    await E(V,['案内をやめて']);await pg.wait_for_timeout(200);r3=await E(L);g3=await E(G)
    print('OK voiceStop' if not g3 and '案内を中止しました' in r3 else 'NG voiceStop %s %s'%(g3,r3))
    await nav();await E(V,['キャンセル']);r4=await E(L);a4=await E("__qa.getVAsk()");g4=await E(G)
    await E(V,['はい']);await pg.wait_for_timeout(200);g5=await E(G)
    print('OK voiceAsk' if '案内を中止しますか' in r4 and a4=='stop' and g4 and not g5 else 'NG voiceAsk %s %s %s %s'%(r4,a4,g4,g5))
    await E(V,['案内を再開して']);await pg.wait_for_timeout(800);r6=await E(L)
    print('OK voiceResume' if 'ファミリーマート テスト店にご案内します。いいですか' in r6 else 'NG voiceResume %s'%r6)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
