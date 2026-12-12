import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令の希望：地図の施設を、ジャンルごと・チェーンごとに表示／非表示できる（前のコンビニ表示を広げた）
EL=[{'type':'node','id':1,'lat':35.68121,'lon':139.76711,'tags':{'shop':'convenience','brand':'セブン-イレブン','name':'セブン-イレブン 丸の内店'}},
 {'type':'node','id':2,'lat':35.68122,'lon':139.76712,'tags':{'shop':'convenience','name':'ローソン 丸の内店'}},
 {'type':'node','id':3,'lat':35.68123,'lon':139.76713,'tags':{'amenity':'fast_food','cuisine':'burger','brand':'マクドナルド','name':'マクドナルド 丸の内店'}},
 {'type':'node','id':4,'lat':35.68124,'lon':139.76714,'tags':{'amenity':'fuel','brand':'ENEOS','name':'ENEOS 丸の内SS'}},
 {'type':'node','id':5,'lat':35.68125,'lon':139.76715,'tags':{'amenity':'dentist','name':'丸の内歯科'}},
 {'type':'node','id':7,'lat':35.68127,'lon':139.76717,'tags':{'highway':'traffic_signals'}},
 {'type':'way','id':6,'center':{'lat':35.68126,'lon':139.76716},'tags':{'amenity':'parking','access':'private'}}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402},has_touch=True)
    await ctx.add_init_script("try{if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('cockpitnav',JSON.stringify({cv:{on:true,mini:false,ch:['7','F']}}))}}catch(e){}")
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));qs=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api' in u:qs.append(u);return await r.fulfill(body=json.dumps({'elements':EL}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    # 前のコンビニ設定（ON・セブンとファミマだけ）を引き継ぐ
    m=await E("(()=>{const p=JSON.parse(localStorage.getItem('cockpitnav')||'{}');return{lbl:document.getElementById('b-cvs').textContent}})()")
    pf=await E("(()=>{document.getElementById('b-cvs').click();return{on:document.getElementById('cv-on').checked,cvs:document.querySelector('[data-ps=cvs]').checked,law:document.querySelector('[data-pc=\"cvs|L\"]').checked,sev:document.querySelector('[data-pc=\"cvs|7\"]').checked}})()")
    print('OK migrate' if m['lbl']=='施設 ON' and pf['on'] and pf['cvs'] and pf['sev'] and not pf['law'] else 'NG migrate %s %s'%(m,pf))
    # 判定：チェーンとジャンル
    c=await E("(()=>{const q=window.__qa,S=q.PSUB();const t=e=>e.tags;return{mc:q.poiMatch({amenity:'fast_food',cuisine:'burger'},S.burger),mcch:(q.poiChain({brand:'マクドナルド'},S.burger)||[])[0],en:(q.poiChain({name:'ENEOS 丸の内SS'},S.fuel)||[])[0],pk:q.poiMatch({amenity:'parking',access:'private'},S.park),pk2:q.poiMatch({amenity:'parking'},S.park),dent:q.poiMatch({amenity:'dentist'},S.dentist)}})()")
    print('OK classify' if c['mc'] and c['mcch']=='mcd' and c['en']=='eneos' and not c['pk'] and c['pk2'] and c['dent'] else 'NG classify %s'%c)
    # ジャンルをON → 読み込み・描画（ローソンは外したので出ない）
    await E("__qa.poiMap().setView([35.6803,139.7603],17,{animate:false})")
    for s in ['burger','fuel','dentist','park']:await E(f"(()=>{{const i=document.querySelector('[data-ps={s}]');i.checked=true;i.dispatchEvent(new Event('change',{{bubbles:true}}))}})()")
    await pg.wait_for_timeout(2500)
    d=await E("(()=>{const t=[...document.querySelectorAll('#map .cvm')].map(e=>e.textContent);return t})()")
    j=' '.join(d)
    print('OK draw' if any('マクドナルド' in x for x in d) and any('ENEOS' in x for x in d) and any('歯科' in x for x in d) and any('セブン' in x for x in d) and not any('ローソン' in x for x in d) and len(d)==4 else 'NG draw %s'%d)
    print('OK query' if qs and 'amenity' in __import__('urllib.parse').parse.unquote(qs[0]) else 'NG query %s'%qs[:1])
    # チェーンを外す → マクドナルドが消える
    await E("(()=>{const i=document.querySelector('[data-pc=\"burger|mcd\"]');i.checked=false;i.dispatchEvent(new Event('change',{bubbles:true}))})()");await pg.wait_for_timeout(200)
    d2=await E("[...document.querySelectorAll('#map .cvm')].map(e=>e.textContent)")
    print('OK chainOff' if not any('マクドナルド' in x for x in d2) and len(d2)==3 else 'NG chainOff %s'%d2)
    # 全部OFF
    await E("(()=>{const i=document.getElementById('cv-on');i.checked=false;i.dispatchEvent(new Event('change'))})()");await pg.wait_for_timeout(200)
    n=await E("document.querySelectorAll('#map .cvm').length");lbl=await E("document.getElementById('b-cvs').textContent")
    print('OK off' if n==0 and lbl=='施設 OFF' else 'NG off %s %s'%(n,lbl))
    # 信号：地図タブのボタンで ON/OFF（名前は出さない）
    await E("(()=>{const i=document.getElementById('cv-on');i.checked=true;i.dispatchEvent(new Event('change'))})()")
    await E("document.getElementById('b-sig').click()");await pg.wait_for_timeout(2500)
    sg=await E("(()=>({lbl:document.getElementById('b-sig').textContent,n:[...document.querySelectorAll('#map .cvm')].filter(e=>e.textContent.includes('🚦')).length,t:[...document.querySelectorAll('#map .cvm')].filter(e=>e.textContent.includes('🚦')).map(e=>e.textContent)}))()")
    await E("document.getElementById('b-sig').click()");await pg.wait_for_timeout(300)
    so=await E("({lbl:document.getElementById('b-sig').textContent,n:[...document.querySelectorAll('#map .cvm')].filter(e=>e.textContent.includes('🚦')).length})")
    print('OK signal' if sg['lbl']=='🚦 信号 ON' and sg['n']==1 and sg['t']==['🚦'] and so['lbl']=='🚦 信号 OFF' and so['n']==0 else 'NG signal %s %s'%(sg,so))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
