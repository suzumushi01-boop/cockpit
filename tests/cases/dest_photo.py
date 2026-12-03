import os,json,asyncio,re
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-03 総司令の希望：スクショや案内状の写真から行き先を設定。徒歩・電車・バス・クルマの行き方、交通費の目安、クルマは駐車場の候補
TXT="中華料理 宝楽\n[住所] 千葉県船橋市本町３−６−６\n[地図] 歩いて10分ぐらい。JR船橋駅の北口のほうから\nTEL 047-433-0000"
DEST=(35.6990,139.9890)
def osrm(u,foot):
  return {"code":"Ok","routes":[{"distance":1200 if foot else 2500,"duration":900 if foot else 420,"legs":[{"steps":[]}],"geometry":{"type":"LineString","coordinates":[[139.98,35.69],[139.989,35.699]]}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':402,'height':874},geolocation={'latitude':35.7016,'longitude':139.9852},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));Q=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'AddressSearch' in u:Q.append(u);return await r.fulfill(body=json.dumps([{"geometry":{"coordinates":[DEST[1],DEST[0]],"type":"Point"},"properties":{"title":"千葉県船橋市本町三丁目6"}}]),content_type='application/json')
      if 'routed-foot' in u:return await r.fulfill(body=json.dumps(osrm(u,True)),content_type='application/json')
      if 'project-osrm' in u:return await r.fulfill(body=json.dumps(osrm(u,False)),content_type='application/json')
      if 'overpass' in u:
        q=r.request.url
        from urllib.parse import unquote
        d=unquote(q)
        if 'railway' in d:
          if '35.70160' in d:return await r.fulfill(body=json.dumps({"elements":[{"type":"node","lat":35.7020,"lon":139.9855,"tags":{"name":"船橋","operator":"東日本旅客鉄道"}}]}),content_type='application/json')
          return await r.fulfill(body=json.dumps({"elements":[{"type":"node","lat":35.6965,"lon":139.9930,"tags":{"name":"大神宮下","operator":"京成電鉄"}}]}),content_type='application/json')
        if 'parking' in d:return await r.fulfill(body=json.dumps({"elements":[{"type":"way","center":{"lat":35.6993,"lon":139.9895},"tags":{"amenity":"parking","name":"本町第一駐車場","fee":"yes","capacity":"12"}},{"type":"node","lat":35.6999,"lon":139.9880,"tags":{"amenity":"parking","access":"private"}}]}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.7016,longitude:139.9852,accuracy:5,altitude:10,speed:0,heading:0}})");await pg.wait_for_timeout(300)
    P=await E("t=>__qa.diParse(t)",TXT)
    print('OK parse' if P['addr'] and P['addr'][0]=='千葉県船橋市本町3-6-6' and '中華料理 宝楽' in P['names'] and P['tel']==['047-433-0000'] else 'NG parse %s'%P)
    P2=await E("t=>__qa.diParse(t)","会場：ホテル○○ 2F\n所在地 東京都千代田区丸の内１丁目９番１号")
    print('OK parse2' if P2['addr'] and P2['addr'][0].startswith('東京都千代田区丸の内1丁目9番1号') else 'NG parse2 %s'%P2)
    # 写真の文字の自動読み取りがない版（Webや古いアプリ）は、貼り付けで使える
    await E("document.getElementById('b-poi').click()");await pg.wait_for_timeout(300)
    await E("document.getElementById('d-img-paste').click()")
    await E("t=>{document.getElementById('d-ocr-t').value=t;document.getElementById('d-ocr-go').click()}",TXT);await pg.wait_for_timeout(1200)
    res=await E("[...document.querySelectorAll('#d-img-res .trip .t')].map(e=>e.textContent)")
    print('OK found' if res==['中華料理 宝楽'] and Q else 'NG found %s %s'%(res,Q))
    await E("document.querySelector('#d-img-res button[data-dhow]').click()");await pg.wait_for_timeout(2500)
    how=await E("document.getElementById('d-how').innerText")
    await pg.screenshot(path='/tmp/dhow.png',full_page=False)
    ok=all(k in how for k in['徒歩','1.2km','15分','0円','電車','船橋（徒歩1分）','大神宮下','運賃の目安 約','バス','クルマ','2.5km','7分','ガソリン代 約20円','本町第一駐車場','有料','12台'])
    print('OK howTable' if ok else 'NG howTable %s'%how)
    print('OK noPrivatePark' if how.count('ここに停める')==1 else 'NG noPrivatePark')
    links=await E("[...document.querySelectorAll('#d-how a.lk')].map(a=>a.href)")
    print('OK transitLinks' if any('transit.yahoo.co.jp' in l and '%E8%88%B9%E6%A9%8B' in l for l in links) and any('travelmode=transit' in l for l in links) and any('transit_mode=bus' in l for l in links) else 'NG transitLinks %s'%links)
    # 燃費とガソリン単価を変えるとガソリン代が変わり、覚える
    await E("()=>{const a=document.getElementById('d-kmpl');a.value='10';a.dispatchEvent(new Event('change'))}");await pg.wait_for_timeout(200)
    how2=await E("document.getElementById('d-how').innerText")
    print('OK fuelEdit' if 'ガソリン代 約44円' in how2 and await E("__qa.pref().kmpl")==10 else 'NG fuelEdit %s'%how2[:300])
    f=await E("[__qa.diRail(2.9),__qa.diRail(12),__qa.diRail(150)]")
    print('OK railTable' if f==[150,240,2500] else 'NG railTable %s'%f)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
