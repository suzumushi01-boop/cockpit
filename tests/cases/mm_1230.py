import os,asyncio
# 2026-12-30 夜 総司令「カニ走りがまだ続く。トンネル内ではやはり朝と変わらない。iPhoneのナビタイムは正確に道を辿れている。負けないで！」
#   道に合わせる（マップマッチング）・トンネルではiPhoneの位置を使わない・向きの見直しは10秒さかのぼって
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    G="(la,lo,sp,h,acc,t)=>__qa.gpsOk({timestamp:t||Date.now(),coords:{latitude:la,longitude:lo,accuracy:acc||5,altitude:5,speed:sp/3.6,heading:h}})"
    # 1) 向きの見直し：1秒ごとの短い動き（12m）でも、10秒さかのぼって北へ動いていれば、heading=255（端末の向き）でなく北
    r=await E(f"(()=>{{const T=Date.now()-6000;for(let i=0;i<6;i++)({G})(36.50+i*0.000108,139.90,44,255,5,T+i*1000);return __qa.stQ.trk}})()")
    print('OK longBase' if r is not None and (r<10 or r>350) else 'NG longBase %s'%r)
    # 2) 案内中は道に寄せる：道（東向き）から15m北にずれた位置 → 道の上・向きは東
    await E("__qa.guideSet({P:[[36.60,139.90],[36.60,139.92],[36.60,139.94]],prog:0,cum:[0,1790,3580],turns:[],name:'x',id:'nav',r:{name:'x'},nav:{dest:{name:'x',lat:36.60,lon:139.94},dist:3580,dur:300}})")
    await E(f"__qa.stQ.trk=95;({G})(36.60014,139.905,50,95)")
    s=await E("[__qa.stQ.lat,__qa.stQ.lon,__qa.stQ.trk]")
    print('OK routeSnap' if abs(s[0]-36.60)<2e-5 and abs(s[2]-90)<2 else 'NG routeSnap %s'%s)
    # 道から100m離れたら寄せない（道を外れたのを隠さない）
    await E(f"({G})(36.6009,139.906,50,90)")
    s2=await E("[__qa.stQ.lat]")
    print('OK noFarSnap' if abs(s2[0]-36.6009)<2e-5 else 'NG noFarSnap %s'%s2)
    await E("__qa.guideSet(null)")
    # 3) トンネル：いまの道がトンネル → 精度20mのiPhoneの位置（横に50m飛ぶ）は使わず推測。トンネルの端を過ぎたらGPSに戻る
    await E("__qa.riSet([{id:9,t:{highway:'trunk',tunnel:'yes',name:'テストトンネル'},g:[[36.70,139.90],[36.70,139.91]]},{id:10,t:{highway:'trunk'},g:[[36.70,139.91],[36.70,139.93]]}])")
    await E(f"({G})(36.70,139.901,60,90)");await E("__qa.riNow()")
    await E(f"({G})(36.70045,139.903,60,90,20)")
    t=await E("[__qa.DRS().on,!!__qa.DRS().tun,__qa.stQ.lat,document.body.classList.contains('dr')]")
    print('OK tunnelIgnore' if t[0] and t[1] and abs(t[2]-36.70)<2e-4 and t[3] else 'NG tunnelIgnore %s'%t)
    await E("__qa.stQ.lat=36.70;__qa.stQ.lon=139.9135;__qa.drTick()")
    await E(f"({G})(36.70,139.914,60,90,8)")
    o=await E("[__qa.DRS().on,__qa.stQ.lon]")
    print('OK tunnelExit' if not o[0] and abs(o[1]-139.914)<1e-4 else 'NG tunnelExit %s'%o)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
