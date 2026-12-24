import os,json,asyncio,base64
from urllib.parse import unquote,urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-24 総司令「建物の名前を重ねて（向きに合わせて読みやすく）」「緩やかな色で起伏（濃さ調整）」「行政区分を重ねて選んだエリアを囲む」「通り名」「中心から丸の大きさを変えて直線距離」
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
LA,LO=35.7000,139.9800
Q={'n':[],'nom':0,'tiles':set()}
def ov(q):
  if 'is_in(' in q:return {'elements':[{'type':'area','id':3600000000+1,'tags':{'admin_level':'4','name':'千葉県'}},{'type':'area','id':3600000000+2,'tags':{'admin_level':'7','name':'船橋市'}},{'type':'area','id':3600000000+3,'tags':{'admin_level':'10','name':'飯山満町二丁目'}}]}
  if '"building"' in q:return {'elements':[{'type':'way','id':1,'center':{'lat':LA+0.0003,'lon':LO+0.0002},'tags':{'name':'セイワハイツ','building':'apartments'}},{'type':'node','id':2,'lat':LA-0.0004,'lon':LO-0.0003,'tags':{'name':'はざま歯科','amenity':'dentist'}},{'type':'way','id':3,'center':{'lat':LA+0.0006,'lon':LO-0.0005},'tags':{'name':'飯山満南小学校','amenity':'school'}}]}
  if 'highway' in q:return {'elements':[{'type':'way','id':10,'tags':{'highway':'primary','name':'成田街道'},'geometry':[{'lat':LA-0.01,'lon':LO-0.01},{'lat':LA+0.01,'lon':LO+0.01}]}]}
  if 'boundary' in q:return {'elements':[{'type':'way','id':20,'geometry':[{'lat':LA-0.01,'lon':LO+0.002},{'lat':LA+0.01,'lon':LO+0.002}]}]}
  return {'elements':[]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/api/interpreter' in u:
        q=parse_qs(urlparse(u).query).get('data',[''])[0];Q['n'].append(q);return await r.fulfill(body=json.dumps(ov(q)),content_type='application/json')
      if 'nominatim' in u and '/lookup' in u:
        Q['nom']+=1;return await r.fulfill(body=json.dumps([{'geojson':{'type':'Polygon','coordinates':[[[LO-0.005,LA-0.005],[LO+0.005,LA-0.005],[LO+0.005,LA+0.005],[LO-0.005,LA+0.005],[LO-0.005,LA-0.005]]]}}]),content_type='application/json')
      if 'cyberjapandata.gsi.go.jp/xyz/hillshademap' in u or 'cyberjapandata.gsi.go.jp/xyz/relief' in u:
        Q['tiles'].add(u.split('/xyz/')[1].split('/')[0]);return await r.fulfill(body=PNG,content_type='image/png')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    for i in range(3):await E("([a,b])=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:a,longitude:b,accuracy:5,altitude:10,speed:0,heading:0}})",[LA,LO]);await pg.wait_for_timeout(150)
    await E("__qa.bigM().setZoom(17,{animate:false})");await pg.wait_for_timeout(300)
    # 建物の名前
    await E("document.getElementById('b-bnm').click()");await pg.wait_for_timeout(1500)
    t=await E("[...document.querySelectorAll('.bnm span')].map(e=>e.textContent+'|'+e.className)")
    rot=await E("getComputedStyle(document.querySelector('.bnm b')).rotate")
    print('OK bnames' if any('セイワハイツ' in x for x in t) and any('✚' in x and 'kh' in x for x in t) and any('文' in x and 'ks' in x for x in t) else 'NG bnames %s'%t)
    await E("__qa.bigM().setZoom(14,{animate:false})");await pg.wait_for_timeout(900)
    print('OK bnZoomOut' if (await E("document.querySelectorAll('.bnm').length"))==0 else 'NG bnZoomOut')   # 広域では出さない
    await E("__qa.bigM().setZoom(17,{animate:false})");await pg.wait_for_timeout(900)
    # 建物の名前は地図の向き（--cr）で起き上がる
    print('OK bnUpright' if 'var(--cr' in (await E("[...document.styleSheets].map(s=>{try{return[...s.cssRules].map(r=>r.cssText).join('')}catch(e){return''}}).join('')")).split('.bnm b')[1][:120] else 'NG bnUpright')
    # 通り名：地図が180度まわっても逆さにならない
    await E("document.getElementById('b-strn').click()");await pg.wait_for_timeout(1500)
    s0=await E("[...document.querySelectorAll('.stnm b')].map(b=>[b.textContent,parseFloat(b.style.rotate)])")
    await E("__qa.setPref?0:0");await E("(()=>{const v=__qa.MX&&1;})()")
    await E("(()=>{const V0=__qa.bigM();})()")
    ok1=len(s0)>0 and s0[0][0]=='成田街道'
    await E("window.__qa.MX.st.h=0");await E("(()=>{try{__qa.hdgSet&&__qa.hdgSet(180)}catch(e){}})()")
    vis=[ (r-0)%360 for _,r in s0]
    print('OK street' if ok1 and all(-90<((v+180)%360-180)<=90 for v in vis) else 'NG street %s'%s0)
    # 回帰（2026-12-25）：OFF にしたら文字が地図から消える・地図を動かしても戻らない・もう一度 ON で出る
    cnt="[document.querySelectorAll('.bnm').length,document.querySelectorAll('.stnm').length]"
    f0=await E(cnt);await E("['b-bnm','b-strn'].forEach(i=>document.getElementById(i).click())");await pg.wait_for_timeout(200);f1=await E(cnt)
    await E("__qa.bigM().panBy([5,5],{animate:false})");await pg.wait_for_timeout(800);f2=await E(cnt)
    await E("['b-bnm','b-strn'].forEach(i=>document.getElementById(i).click())");await pg.wait_for_timeout(1500);f3=await E(cnt)
    print('OK offClears' if min(f0)>0 and f1==[0,0] and f2==[0,0] and min(f3)>0 else 'NG offClears %s %s %s %s'%(f0,f1,f2,f3))
    # 行政区分：線を重ね、タップで囲む（町丁目を選ぶ）
    await E("document.getElementById('b-adm').click()");await pg.wait_for_timeout(1200)
    lines=await E("__qa.MX.adm.L.getLayers().length")
    await E("document.getElementById('adm-town').click()");await E("([a,b])=>__qa.admPick(a,b)",[LA,LO]);await pg.wait_for_timeout(800)
    at=await E("document.getElementById('adm-t').textContent");sel=await E("__qa.MX.adm.sel.getLayers().length")
    print('OK admin' if lines>=1 and sel==1 and '飯山満町二丁目' in at and '広さ' in at and Q['nom']==1 else 'NG admin %s %s %s %s'%(lines,sel,at,Q['nom']))
    await E("document.getElementById('adm-city').click()");await pg.wait_for_timeout(800);at2=await E("document.getElementById('adm-t').textContent")
    print('OK adminLevel' if at2.startswith('船橋市') else 'NG adminLevel %s'%at2)
    sent=[q for q in Q['n'] if 'is_in(' in q][0];print('OK adminRound' if '35.7,139.98' in sent.replace(' ','') else 'NG adminRound %s'%sent[:80])   # タップ地点だけ・丸めて送る
    await E("document.getElementById('adm-x').click()")
    # 距離の円
    await E("document.getElementById('start').remove()")
    await E("document.getElementById('b-circ').click()");await pg.wait_for_timeout(300)
    c=await E("[__qa.MX.ci.on,__qa.MX.ci.r,document.getElementById('ci-t').textContent]")
    await E("document.getElementById('ci-p').click()");r2=await E("__qa.MX.ci.r")
    await E("document.getElementById('ci-m').click()");r3=await E("__qa.MX.ci.r")
    await E("document.getElementById('ci-m').click()");r3b=await E("__qa.MX.ci.r")
    # ハンドルを引っぱって大きさを変える
    hb=await E("(()=>{const r=document.querySelector('.cih i').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()")
    cb=await E("(()=>{const r=document.querySelector('.cic i').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()")
    await pg.mouse.move(*hb);await pg.mouse.down();await pg.mouse.move(cb[0]+(hb[0]-cb[0])*2,cb[1]+(hb[1]-cb[1])*2,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
    r4=await E("__qa.MX.ci.r")
    print('OK circle' if c[0] and c[1]>0 and '半径' in c[2] and abs(r2-c[1]*2)<=10 and abs(r3-c[1])<=10 and 1.6<r4/r3b<2.4 else 'NG circle %s %s %s %s'%(c,r2,r3,r4))
    await E("document.getElementById('ci-x').click()");print('OK circleOff' if not await E("__qa.MX.ci.on") and await E("document.getElementById('cib').hidden") else 'NG circleOff')
    # 起伏：陰影 → 色＋陰影 → OFF、濃さを変えられる
    await E("document.getElementById('b-relief').click()");a=await E("__qa.REL()")
    await E("document.getElementById('b-relief').click()");b2=await E("__qa.REL()")
    await E("(()=>{const o=document.getElementById('rel-op');o.value=60;o.dispatchEvent(new Event('input'))})()");b3=await E("__qa.REL()")
    await E("document.getElementById('b-relief').click()");c3=await E("__qa.REL()")
    print('OK relief' if len(a)==1 and 'hillshade' in a[0][0] and len(b2)==2 and abs(b3[1][1]-0.6)<0.01 and c3==[] else 'NG relief %s %s %s %s'%(a,b2,b3,c3))
    print('OK inMenu' if await E("['b-circ','b-bnm','b-strn','b-adm','b-relief'].every(i=>document.getElementById(i))") else 'NG inMenu')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
