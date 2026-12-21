import os,asyncio,json
# 2026-12-21 総司令「日没エリアと日照エリアが分かる工夫（オンオフ）」「西日のアナウンスは晴れの日だけ」「お気に入りの入り口にCSV（ジャンル、名前、住所、電話番号、備考）」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    # 晴れの判定
    r=await E("""(()=>{const t=new Date(Date.now()-600000).toISOString().slice(0,13)+':00';const mk=(cc,pr)=>({hourly:{time:[t],cloud_cover:[cc],precipitation:[pr]}});
      __qa.setFc(mk(20,0));const a=__qa.sunnyNow();__qa.setFc(mk(90,0));const b=__qa.sunnyNow();__qa.setFc(mk(10,1.2));const c=__qa.sunnyNow();__qa.setFc(null);const d=__qa.sunnyNow();return [a,b,c,d]})()""")
    print('OK sunnyOnly' if r==[True,False,False,False] else 'NG sunnyOnly %s'%r)
    # 昼夜：12/21 16:29（東京の日の入りごろ）の境目は東京付近の緯度を通る
    la=await E("(()=>{const P=__qa.dnPoly(Date.parse('2026-12-21T07:29:00Z'),0,140);const q=P.find(x=>Math.abs(x[1]-140)<0.5);return q&&q[0]})()")
    await E("document.getElementById('b-dn').click()");await pg.wait_for_timeout(200)
    n1=await E("[document.getElementById('b-dn').textContent,document.querySelectorAll('#nd path.leaflet-interactive, #nd svg path').length]")
    await E("document.getElementById('b-dn').click()");await pg.wait_for_timeout(200)
    n2=await E("document.getElementById('b-dn').textContent")
    print('OK dayNight' if la and 33<la<38 and n1[0]=='🌗 昼夜 ON' and n2=='🌗 昼夜 OFF' else 'NG dayNight %s %s %s'%(la,n1,n2))
    # CSV：見出しつき・緯度経度つき・分類にないジャンルは「その他」＋備考に残す・電話番号
    csv='ジャンル,名前,住所,電話番号,備考,緯度,経度\\n洗車場,"テスト洗車, 船橋",千葉県船橋市1-2-3,047-000-0000,夜も営業,35.70,139.98\\nラーメン,麺屋テスト,千葉県船橋市4-5-6,,こってり,35.71,139.99\\n'
    await E("t=>__qa.favCsv(t)",csv.replace('\\n','\n'));await pg.wait_for_timeout(800)
    r=await E("(()=>{const F=JSON.parse(localStorage.getItem('cockpitnav-favs')||'[]');const a=F.find(f=>f.name==='テスト洗車, 船橋'),b=F.find(f=>f.name==='麺屋テスト');const C=JSON.parse(localStorage.getItem('cockpitnav')||'{}').cats||[];return a&&b?[C[a.cat]||a.cat,a.tel,a.memo,b.cat,b.memo]:[F.length]})()")
    print('OK csvImport' if r==['洗車場','047-000-0000','夜も営業',9,'ラーメン・こってり'] else 'NG csvImport %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
