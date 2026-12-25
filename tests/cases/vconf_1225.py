import os,asyncio,json
# 2026-12-25 総司令「クルマで1分先のファミリーマートにご案内します。いいですか？→はい→案内開始／いいえ→どうしましょうか→セブンイレブンに行きたい」と追加の7項目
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
    n0=len(qs);await E(V,['いいえ']);await pg.wait_for_timeout(300);r0=await E(L)
    print('OK noNotSearch' if len(qs)==n0 and 'を探します' not in r0 and 'わかりました' in r0 else 'NG noNotSearch %s'%r0)
    await E(V,['目的地はファミリーマート']);await pg.wait_for_timeout(1500)
    r1=await E(L);a1=await E("__qa.getVAsk()")
    print('OK nearestFirst' if '2件見つかりました。いちばん近い、クルマで1分先のファミリーマート テスト店にご案内します。いいですか' in r1 and a1=='go' else 'NG nearestFirst %s %s'%(r1,a1))
    await E(V,['いいえ']);r2=await E(L);a2=await E("__qa.getVAsk()")
    print('OK noAgain' if 'どうしましょうか' in r2 and a2=='more' and await E("__qa.getVGo()") is None else 'NG noAgain %s %s'%(r2,a2))
    await E(V,['次']);await pg.wait_for_timeout(800);r2b=await E(L)
    print('OK nextCand' if '2番目の候補、' in r2b and '遠い店' in r2b else 'NG nextCand %s'%r2b)
    await E(V,['セブンイレブンに行きたい']);await pg.wait_for_timeout(1500);r3=await E(L);a3=await E("__qa.getVAsk()")
    print('OK moreRequest' if 'セブン-イレブン テスト店にご案内します。いいですか' in r3 and a3=='go' else 'NG moreRequest %s %s'%(r3,a3))
    await E(V,['OK']);await pg.wait_for_timeout(300);r4=await E(L);a4=await E("__qa.getVAsk()")
    print('OK yesGo' if '案内を開始します' in r4 and a4 is None else 'NG yesGo %s %s'%(r4,a4))
    await E("__qa.stopGuideQA&&__qa.stopGuideQA()")
    S['osrm']=False;await E(V,['コンビニを探して']);await pg.wait_for_timeout(6500);r5=await E(L);a5=await E("__qa.getVAsk()")
    print('OK cvsConfirmDist' if 'メートル先の' in r5 and 'いいですか' in r5 and a5=='go' else 'NG cvsConfirmDist %s %s'%(r5,a5))
    await pg.wait_for_timeout(27000);a6=await E("__qa.getVAsk()");g6=await E("__qa.getVGo()");m6=await E(L)
    print('OK noAnswerNoGo' if a6 is None and g6 is None and '案内を開始' not in m6 else 'NG noAnswerNoGo %s %s %s'%(a6,g6,m6))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
