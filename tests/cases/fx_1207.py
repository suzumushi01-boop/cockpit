import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令「これも全てやって。オンオフも可能に」：洗車おすすめ日・雨雲接近の声・駐車の自動記録・施設タップで案内・ルート沿いの施設・声で施設を探す
EL=[{'type':'node','id':1,'lat':35.68125,'lon':139.76715,'tags':{'amenity':'fast_food','cuisine':'burger','brand':'マクドナルド','name':'マクドナルド 東京駅店'}},
    {'type':'node','id':2,'lat':35.6900,'lon':139.7800,'tags':{'amenity':'fast_food','cuisine':'burger','brand':'マクドナルド','name':'マクドナルド 遠い店'}}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api' in u:return await r.fulfill(body=json.dumps({'elements':EL}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    # ON/OFF ボタン
    t=await E("""(()=>{const b=document.querySelector('[data-fx=rain]'),a=b.textContent;b.click();const c=b.textContent,o=__qa.fxOn('rain');b.click();return{a,c,o,n:document.querySelectorAll('[data-fx]').length,on:__qa.fxOn('rain')}})()""")
    print('OK toggle' if t['n']==6 and t['a'].endswith('ON') and t['c'].endswith('OFF') and not t['o'] and t['on'] else 'NG toggle %s'%t)
    # 声で施設：チェーン名・種類名・「いちばん近い」で釣具を拾わない
    v=await E("""(()=>{const f=s=>{const r=__qa.vpoiFind(s);return r?r.sid+':'+(r.c?r.c[0]:''):null};return[f('近くのマクドナルド'),f('いちばん近い歯医者'),f('近くの駅'),f('近くのスタバ'),f('いちばん近いガスト')]})()""")
    print('OK vpoiFind' if v[0]=='burger:mcd' and v[1]=='dentist:' and v[2]=='station:' and v[4]=='famires:gusto' else 'NG vpoiFind %s'%v)
    # 雨雲接近：いま乾いていて、この先降る → 何コマ後か
    r=await E("[__qa.fxRainNext([0,0,0,0.5,1]),__qa.fxRainNext([0.3,0,0,1]),__qa.fxRainNext([0,0,0,0,0])]")
    print('OK rainNext' if r==[2,None,None] else 'NG rainNext %s'%r)
    # 洗車おすすめ日
    w=await E("""(()=>{const t=[];const d0=new Date(Date.now()+9*3600e3);for(let i=0;i<8;i++){const d=new Date(d0.getTime()+i*864e5);t.push(d.toISOString().slice(0,10))}
      const D={time:t,precipitation_probability_max:[90,10,10,80,10,10,10,10],precipitation_sum:[5,0,0,3,0,0,0,0],wind_gusts_10m_max:[5,5,5,5,15,5,5,5]};
      return __qa.fxWashPick(D,{}).map(x=>x.day===t[1]?1:x.day===t[2]?2:x.day===t[4]?4:x.day===t[5]?5:x.day===t[6]?6:-1)})()""")
    print('OK washPick' if w==[1,5,6] else 'NG washPick %s'%w)
    # 2026-12-25 下回りは別：前の日に雨→「雨のあと」が先、翌日が強い雨・凍る日は外す
    u=await E("""(()=>{const t=[];const d0=new Date(Date.now()+9*3600e3);for(let i=-2;i<8;i++){const d=new Date(d0.getTime()+i*864e5);t.push(d.toISOString().slice(0,10))}
      const D={time:t,precipitation_probability_max:[0,0,90,10,10,70,10,10,10,10],precipitation_sum:[0,0,5,0,0,3,0,0,0,0],wind_gusts_10m_max:[5,5,5,15,5,5,5,5,5,5],temperature_2m_max:[9,9,9,9,9,9,9,1,9,9]};
      return __qa.fxUnderPick(D).map(x=>[t.indexOf(x.day)-2,x.wet])})()""")
    print('OK underPick' if u==[[1,True],[4,True],[6,False]] else 'NG underPick %s'%u)
    h=await E("""(()=>{const t=[];const d0=new Date(Date.now()+9*3600e3);for(let i=-2;i<8;i++){const d=new Date(d0.getTime()+i*864e5);t.push(d.toISOString().slice(0,10))}
      __qa.fxSetDay({time:t,precipitation_probability_max:t.map(()=>0),precipitation_sum:t.map(()=>0),wind_gusts_10m_max:t.map(()=>3),temperature_2m_max:t.map(()=>10)});const d=document.createElement('div');d.innerHTML=__qa.washDayHtml();return d.textContent})()""")
    print('OK washTwo' if 'ボディ' in h and '下回り' in h else 'NG washTwo %s'%h)
    # ルート沿い：ルートから300m以内だけ
    a=await E("""(()=>{__qa.setGuideP([[35.68,139.76],[35.69,139.76]]);const f=__qa.poiAlong();const r=[f(35.685,139.7605),f(35.685,139.775)];__qa.setGuideP(null);return r})()""")
    print('OK along' if a==[True,False] else 'NG along %s'%a)
    # 施設タップ → 案内のボタン
    await E("(()=>{const i=document.querySelector('[data-ps=burger]');i.checked=true;i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    await E("__qa.poiMap().setView([35.6812,139.7671],17,{animate:false})");await pg.wait_for_timeout(2500)
    tp=await E("""(()=>{const m=document.querySelector('#map .cvm.leaflet-interactive');if(!m)return'nomarker';m.dispatchEvent(new MouseEvent('click',{bubbles:true}));const p=document.querySelector('.poipop');return p?p.textContent:'nopop'})()""")
    print('OK tap' if 'マクドナルド 東京駅店' in tp and 'ここへ案内' in tp else 'NG tap %s'%tp)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
