import os,asyncio,json
# 2026-12-21 総司令「駅をタップすると周辺地図に飛ぶように」
# 2026-12-22 総司令「電車の路線図は、なにやらおかしい。首都圏全体の鉄道路線簡易地図から希望する線路をつついて、その鉄道の路線図を出す方が、地下鉄と地上鉄道がごちゃごちゃにならなくて済みそう」「戻るのマークも移動可能に」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
def n(i,la,lo,nm):return {"type":"node","id":i,"lat":la,"lon":lo,"tags":{"name":nm}}
# JR（地上）：甲→乙→丙→丁 の順。地下鉄：すぐ横を走る X→Y→Z（乙の近くに Y）。同じ JR の逆向きの路線（駅が少ない）もある
EL={"elements":[
 {"type":"relation","id":1,"tags":{"name":"JRテスト線 (下り)","route":"train","colour":"#00b2e5","operator":"JR東日本"},"members":[{"type":"node","ref":102,"role":"stop"},{"type":"way","ref":9,"role":""},{"type":"node","ref":104,"role":"stop"},{"type":"node","ref":101,"role":"stop"},{"type":"node","ref":103,"role":"stop"}]},
 {"type":"relation","id":2,"tags":{"name":"JRテスト線 (上り)","route":"train","operator":"JR東日本"},"members":[{"type":"node","ref":103,"role":"stop"},{"type":"node","ref":102,"role":"stop"}]},
 {"type":"relation","id":3,"tags":{"name":"メトロテスト線","route":"subway","colour":"F39700","operator":"東京メトロ"},"members":[{"type":"node","ref":201,"role":"stop"},{"type":"node","ref":202,"role":"stop_entry_only"},{"type":"node","ref":203,"role":"stop"}]},
 n(101,35.700,139.990,"丙"),n(102,35.700,139.950,"甲駅"),n(103,35.700,140.010,"丁"),n(104,35.700,139.970,"乙"),
 n(201,35.705,139.960,"X"),n(202,35.7005,139.9705,"Y"),n(203,35.705,139.985,"Z")]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    st={'ovp':0}
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'interpreter' in u and 'route' in u and 'subway' in u:st['ovp']+=1;return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'interpreter' in u or '/ovp' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.7003,longitude:139.9702,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("document.getElementById('b-rlsch').click()");await pg.wait_for_timeout(1500)
    # 全体図：地上の鉄道だけ（地下鉄は出ない）・JR は上りと下りを1本にまとめる
    r=await E("[!document.getElementById('rlsch').hidden,!!document.querySelector('#rls-body svg.rnmap'),[...document.querySelectorAll('#rls-body .rnchips button')].map(x=>x.firstChild&&x.childNodes[1].textContent)]")
    print('OK overview' if r[0] and r[1] and r[2]==['JRテスト線'] and st['ovp']==1 else 'NG overview %s %s'%(r,st))
    await E("document.querySelector('[data-rnty=s]').click()");await pg.wait_for_timeout(200)
    r2=await E("[...document.querySelectorAll('#rls-body .rnchips button')].map(x=>x.childNodes[1].textContent)")
    await E("document.querySelector('[data-rnty=a]').click()");await pg.wait_for_timeout(200)
    r3=await E("[...document.querySelectorAll('#rls-body .rnchips button')].map(x=>x.childNodes[1].textContent)")
    print('OK typeTabs' if r2==['メトロテスト線'] and sorted(r3)==['JRテスト線','メトロテスト線'] else 'NG typeTabs %s %s'%(r2,r3))
    # 線をつつく → その路線の駅だけを路線の順に。今いちばん近い駅が黄色
    await E("document.querySelector('#rls-body svg [data-rnl=\"1\"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))");await pg.wait_for_timeout(200)
    r=await E("[[...document.querySelectorAll('#rls-body .rlst b')].map(x=>x.textContent),(document.querySelector('#rls-body .rlst.me b')||{}).textContent,document.querySelector('#rls-body .rnhead').textContent]")
    print('OK schOrder' if r[0]==['甲','乙','丙','丁'] and r[1]=='乙' and 'JR東日本' in r[2] else 'NG schOrder %s'%r)
    # 地下鉄の路線図に Y は入るが、JR の駅は混ざらない
    await E("document.querySelector('[data-rnback]').click()");await pg.wait_for_timeout(100)
    await E("[...document.querySelectorAll('#rls-body .rnchips button')].find(x=>x.textContent.includes('メトロ')).click()");await pg.wait_for_timeout(200)
    r=await E("[...document.querySelectorAll('#rls-body .rlst b')].map(x=>x.textContent)")
    print('OK noMix' if r==['X','Y','Z'] else 'NG noMix %s'%r)
    # 駅を押すと大地図がその駅の周りへ
    await E("document.querySelectorAll('#rls-body .rlst')[2].click()");await pg.wait_for_timeout(300)
    c=await E("(()=>{const c=__qa.bigM().getCenter();return [document.getElementById('rlsch').hidden,+c.lat.toFixed(3),+c.lng.toFixed(3)]})()")
    print('OK schJump' if c==[True,35.705,139.985] else 'NG schJump %s'%c)
    # 開き直しても読み直さない（端末に覚えている）
    await pg.reload();await pg.wait_for_timeout(900);await E("document.getElementById('go').click()")
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.7003,longitude:139.9702,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("document.getElementById('b-rlsch').click()");await pg.wait_for_timeout(500)
    n2=await E("document.querySelectorAll('#rls-body .rnchips button').length")
    print('OK cached' if st['ovp']==1 and n2>=1 else 'NG cached %s %s'%(st,n2))
    # 戻るのマークも動かせる
    mv=await E("document.getElementById('vback').classList.contains('mvok')")
    print('OK vbackMove' if mv else 'NG vbackMove')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
