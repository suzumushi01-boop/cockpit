import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 総司令の指定（2026-11-30）：飛行機は10km以内なら高度に関係なくアナウンス。便名・航路・機種・見える方向。1便1回、12km より離れたらまた言える。地上の機は言わない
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
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("__qa.setSt({gps:true,lat:35.70,lon:140.00,hdg:0,trk:0})")
    # 東へ約8km（3時の方向）・高度1,722m：言う。航路の対応がある便
    A="{id:'a1',cs:'ASA864',ty:'A332',lat:35.70,lon:140.088,alt:1722,trk:270,gs:540}"
    Far="{id:'a2',cs:'JAL4',ty:'A35K',lat:35.82,lon:140.00,alt:2934,trk:180,gs:547}"     # 北へ約13km：言わない
    Gnd="{id:'a3',cs:'SKY117',ty:'B738',lat:35.70,lon:140.01,alt:0,trk:0,gs:0}"          # 地上：言わない
    for _ in range(3):await E("__qa.acTest([%s,%s,%s])"%(A,Far,Gnd));await pg.wait_for_timeout(100)   # 航路待ちの2回を越える
    L=await E("__sayLog.slice()")
    print('OK says10km' if len(L)==1 and '864便' in L[0] and '3時の方向' in L[0] and 'A330-200' in L[0] else 'NG says10km %s'%L)
    print('OK notFarNotGround' if not any('日本航空' in x or 'スカイマーク' in x for x in L) else 'NG notFarNotGround %s'%L)
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    print('OK once' if len(await E("__sayLog.slice()"))==1 else 'NG once')
    await E("__qa.acTest([{id:'a1',cs:'ASA864',ty:'A332',lat:35.70,lon:140.20,alt:1722}])")   # 約18km：離れた
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    L=await E("__sayLog.slice()");print('OK againAfterLeave' if len(L)==2 else 'NG againAfterLeave %s'%L)
    await E("__qa.setSt({hdg:NaN,trk:NaN})");H2="{id:'a4',cs:'ANA21',ty:'B788',lat:35.75,lon:140.00,alt:9000}"   # 北へ約5.5km・高度9,000m（高度に関係なく）・向きが分からない→方角
    for _ in range(3):await E("__qa.acTest([%s])"%H2)
    L=await E("__sayLog.slice()");print('OK anyAltCompass' if len(L)==3 and '全日空 21便' in L[2] and '北の方向' in L[2] else 'NG anyAltCompass %s'%L)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
