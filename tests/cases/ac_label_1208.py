import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 飛び方の読み上げ（総司令 2026-12-01）：新しく近づいた便は飛び方も添える。近くの便が着陸進入・離陸・待機・着陸やり直しに変わったら一言。同じ内容はくり返さない。上昇・降下・旋回への変化は読まない
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice'}));window.__sayLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    # 2026-12-08 総司令「青文字が読みづらい。高度は数字だけ、5000m以上は緑、2000m以上はオレンジ」
    await E("document.querySelector('[data-wx=ac]').click()");await pg.wait_for_timeout(300)
    await E("__qa.acTest([{id:'h1',cs:'ANA298',ty:'A321',lat:35.70,lon:139.80,alt:6000,trk:90,gs:700,vr:0},{id:'h2',cs:'ANA872',ty:'B788',lat:35.66,lon:139.74,alt:2500,trk:90,gs:400,vr:-5},{id:'h3',cs:'JAL436',ty:'B738',lat:35.64,lon:139.70,alt:900,trk:90,gs:300,vr:-5}])")
    r=await E("""[...document.querySelectorAll('.acm .acl span')].map(s=>({c:getComputedStyle(s).color,b:s.querySelector('b')?[s.querySelector('b').textContent,s.querySelector('b').style.color]:null,t:s.textContent}))""")
    def f(n):
      return next((x for x in r if n in x['t']),None)
    a,b2,c=f('298'),f('872'),f('436')
    ok=a and b2 and c and a['b'][0]=='6,000' and 'm' not in a['b'][0] and a['b'][1] in ('rgb(59, 227, 106)','#3be36a') and b2['b'][1] in ('rgb(255, 159, 46)','#ff9f2e') and c['b'][1]=='inherit' and all(x['c']!='rgb(57, 208, 255)' and 'rgb(42' not in x['c'] for x in r)
    print('OK acLabel' if ok else 'NG acLabel %s'%r)
    # 帯なし（地図が見える）・行き先が分からない便も飛び方から片方を出す
    g=await E("""(()=>{const s=document.querySelector('.acm .acl span');const c=getComputedStyle(s);return{bg:c.backgroundColor,g1:__qa.acRouteGuess('羽田を離陸・上昇'),g2:__qa.acRouteGuess('成田へ着陸進入'),g3:__qa.acRouteGuess('上昇中')}})()""")
    print('OK noBand' if g['bg'] in ('rgba(0, 0, 0, 0)','transparent') and g['g1']=='羽田 → ？' and g['g2']=='？ → 成田' and g['g3']=='' else 'NG noBand %s'%g)
    # 12/12：効果音モードでも飛行機は声で読む・字幕は ON/OFF
    v=await E("""(()=>{window.__vLog=[];const m=[];const om=window.msg;const q=window.__qa;q.acOut('全日空1便、はねだ発 新千歳行き');const a=__vLog.slice(),t1=document.body.innerText.includes('✈ 全日空1便');
      document.getElementById('b-acsub').click();const lb=document.getElementById('b-acsub').textContent;window.__vLog=[];q.acOut('日本航空2便');const b=__vLog.slice();document.getElementById('b-acsub').click();return{a,t1,lb,b}})()""")
    print('OK acSpeak' if any('全日空1便' in x for x in v['a']) and v['t1'] and v['lb']=='飛行機の字幕 OFF' and any('日本航空2便' in x for x in v['b']) else 'NG acSpeak %s'%v)
    # 12/13：日本航空＝赤字・全日空＝青字・そのほか＝黒・軍用＝深緑・ヘリ＝オレンジ（高度の数字は緑／オレンジのまま）
    c=await E("[__qa.acTxtC({cs:'JAL1'}),__qa.acTxtC({cs:'ANA2'}),__qa.acTxtC({cs:'SKY3'}),__qa.acTxtC({cs:'X',mil:true}),__qa.acTxtC({cs:'JA9'},true)]")
    print('OK acColor' if c==['#d41c1c','#1450d8','#111418','#24470f','#ff7a00'] else 'NG acColor %s'%c)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
