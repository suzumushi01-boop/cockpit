import os,asyncio,json
# 2026-12-21 総司令「はい、コックピット→どうしましたか？→目的地→施設名・住所・電話番号で検索」「設定の変更→飛行機の音・地図の種類・縮尺」「○○を探して」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
NOM=[{"name":"テスト駅","display_name":"テスト駅, 船橋市, 千葉県","lat":"35.701","lon":"139.985"},{"name":"テスト駅前","display_name":"テスト駅前, 船橋市, 千葉県","lat":"35.702","lon":"139.986"}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    qs=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'nominatim.openstreetmap.org/search' in u:qs.append(u);return await r.fulfill(body=json.dumps(NOM),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'msearch.gsi.go.jp' in u:return await r.fulfill(body='[]',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    V="(a)=>{window.__vLog=[];__qa.onVoice(a,true);return __vLog.filter(x=>x.startsWith('ja:')).join('|')}"
    r1=await E(V,['はい、コックピット'])
    r2=await E(V,['目的地'])
    print('OK wakeAsk' if 'どうしましたか' in r1 and 'どこへ行きますか' in r2 and await E("__qa.getVAsk()")=='dest' else 'NG wakeAsk %s / %s'%(r1,r2))
    await E(V,['テスト駅']);await pg.wait_for_timeout(800)
    r3=await E("__vLog.filter(x=>x.startsWith('ja:')).join('|')")
    a3=await E("__qa.getVAsk()")
    r4=await E(V,['はい'])   # 12/25：何件かあるときは、いちばん近い1件を「いいですか？」と確かめてから案内する
    print('OK destPick' if '2件見つかりました。いちばん近い、' in r3 and 'テスト駅' in r3 and 'いいですか' in r3 and a3=='go' and '案内を開始します' in r4 and await E("__qa.getVAsk()") is None else 'NG destPick %s / %s / %s'%(r3,a3,r4))
    r5=await E(V,['設定の変更'])
    r6=await E(V,['飛行機の音を消して'])
    c6=await E("Object.keys(JSON.parse(localStorage.getItem('cockpitnav')).acCatOff||{}).length")
    r7=await E(V,['地図を航空写真にして'])
    b7=await E("__qa.viewCfg('big').base")
    print('OK setCmd' if '何を変えますか' in r5 and '止めました' in r6 and c6>=5 and b7=='航空写真' else 'NG setCmd %s / %s / %s / %s %s'%(r5,r6,c6,r7,b7))
    n0=len(qs);await E(V,['オートバックスを探して']);await pg.wait_for_timeout(800)
    r8=await E("__vLog.filter(x=>x.startsWith('ja:')).join('|')")
    print('OK freeSearch' if len(qs)>n0 and 'オートバックス' in qs[-1].encode().decode() or 'オートバックスを探します' in r8 else 'NG freeSearch %s %s'%(r8,qs[-1:]))
    print('OK vNum' if await E("[__qa.vNum('2番'),__qa.vNum('さんばん'),__qa.vNum('3番目')]")==[2,3,3] else 'NG vNum')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
