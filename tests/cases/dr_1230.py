import os,asyncio
# 2026-12-30 総司令「高速道路を走っているのに、近所の一般道の案内が出る。過去1分間の走行道路を見て騙されないように」「トンネル内の精度…ジャイロなどを駆使して」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    G="(la,lo,sp,h,acc)=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:la,longitude:lo,accuracy:acc||5,altitude:5,speed:sp/3.6,heading:h}})"
    # 高速（東西・北側）と一般道（東西・南へ20m）
    await E("""__qa.riSet([{id:1,t:{highway:'motorway',ref:'E6',name:'常磐自動車道'},g:[[35.7000,139.9000],[35.7000,139.9300]]},{id:2,t:{highway:'secondary',ref:'8',name:'船橋我孫子線',lanes:'2'},g:[[35.6998,139.9000],[35.6998,139.9300]]}])""")
    await E(f"({G})(35.70002,139.905,90,90)");await E("__qa.riNow()")
    a=await E("[__qa.RIH().cls,__qa.riHw()]")
    await E(f"({G})(35.69982,139.906,90,90)");await E("__qa.riNow()")
    b1=await E("[__qa.RIH().cls,__qa.riHw()]")
    await E(f"({G})(35.69978,139.907,20,90)");await E("__qa.RIH().slow=Date.now()-25000;__qa.riNow()")
    c=await E("[__qa.RIH().cls]")
    print('OK hwLock' if a==['hw',True] and b1==['hw',True] and c==['gen'] else 'NG hwLock %s %s %s'%(a,b1,c))
    # 手動「高速」：渋滞でゆっくり・一般道が近くても高速のまま → ランプを通って高速から離れたら自動に戻る
    await E(f"({G})(35.70002,139.905,90,90)");await E("__qa.riNow();__qa.hwSw()")
    await E(f"({G})(35.69982,139.907,15,90)");await E("__qa.RIH().slow=Date.now()-300000;__qa.riNow()")
    m1=await E("[__qa.RIH().man,__qa.RIH().cls,__qa.riHw(),document.getElementById('b-hwsw').textContent]")
    await E("__qa.riSet([{id:1,t:{highway:'motorway'},g:[[35.7000,139.9000],[35.7000,139.9300]]},{id:3,t:{highway:'motorway_link'},g:[[35.6990,139.9300],[35.6990,139.9400]]},{id:2,t:{highway:'secondary'},g:[[35.6950,139.9300],[35.6950,139.9500]]}])")
    await E(f"({G})(35.69902,139.935,40,90)");await E("__qa.riNow()")
    await E(f"({G})(35.69502,139.945,40,90)");await E("__qa.riNow();__qa.riNow()")
    m2=await E("[__qa.RIH().man,__qa.RIH().cls,document.getElementById('b-hwsw').textContent]")
    print('OK manualHw' if m1[0]=='hw' and m1[1]=='hw' and m1[2] and '高速' in m1[3] and m2[0] is None and m2[1]=='gen' and '自動' in m2[2] else 'NG manualHw %s %s'%(m1,m2))
    # トンネル：60km/hで北へ → GPSが止まる → 推測で北へ進む
    await E(f"({G})(35.70,139.95,60,0)");await pg.wait_for_timeout(700)
    await E("__qa.stQ.fixAt=Date.now()-3000");await E("__qa.drTick()");await pg.wait_for_timeout(1100);await E("__qa.drTick()")
    d=await E("({on:__qa.DRS().on,lat:__qa.stQ.lat,lon:__qa.stQ.lon,cls:document.body.classList.contains('dr')})")
    # 案内の道（東へ）があれば、その道に沿って進む
    await E("__qa.guideSet({P:[[35.70,139.95],[35.70,139.96],[35.70,139.97]],prog:0,cum:[0,906,1812],turns:[],name:'x',id:'nav',r:{name:'x'},nav:{dest:{name:'x',lat:35.70,lon:139.97},dist:1812,dur:120}})")
    await E("__qa.stQ.lat=35.70;__qa.stQ.lon=139.95");await pg.wait_for_timeout(600);await E("__qa.drTick()")
    e=await E("({lat:__qa.stQ.lat,lon:__qa.stQ.lon,mode:__qa.DRS().mode})")
    g1=await E(f"(()=>{{if(!__qa.DRS().on){{__qa.stQ.fixAt=Date.now()-3000;__qa.drTick()}}const on0=__qa.DRS().on,l0=__qa.stQ.lon;({G})(35.70,139.97,60,90,80);return[on0?__qa.stQ.lon:l0,__qa.DRS().on||!on0]}})()")   # 精度80mのGPSは使わない
    g2=await E(f"(()=>{{({G})(35.70,139.975,60,90,8);return[__qa.stQ.lon,__qa.DRS().on]}})()")   # 同じ瞬間に読む（自動検査の窓は位置の許可が無く、GPSの失敗が割り込むことがある）
    await E("__qa.guideSet(null)")
    print('OK tunnelDR' if d['on'] and d['cls'] and d['lat']>35.70005 and abs(d['lon']-139.95)<1e-4 and e['mode']=='route' and e['lon']>139.95002 and abs(e['lat']-35.70)<5e-5 and g1[0]<139.969 and g1[1] and abs(g2[0]-139.975)<2e-4 and not g2[1] else 'NG tunnelDR %s %s %s %s'%(d,e,g1,g2))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
