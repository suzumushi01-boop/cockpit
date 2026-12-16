import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-01 総司令の報告「横にするとバグる」：iPhoneアプリで横向きにすると縦向きの上下余白（上62・下42）が残る。横向きのアプリでは上下余白を使わない
async def run(b,cap):
    ctx=await b.new_context(viewport={'width':402,'height':874});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    if cap:await ctx.add_init_script("window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'ios',Plugins:{}}")
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/');await pg.wait_for_timeout(1000)
    S=lambda:pg.evaluate("(()=>{const c=getComputedStyle(document.getElementById('ck'));return{cl:document.documentElement.classList.contains('capL'),pt:c.paddingTop,pb:c.paddingBottom}})()")
    a=await S();await pg.set_viewport_size({'width':874,'height':402});await pg.wait_for_timeout(900);c=await S()
    await pg.set_viewport_size({'width':402,'height':874});await pg.wait_for_timeout(900);d=await S()
    await ctx.close();return a,c,d,errs
async def shrunk(b):
    # 2026-12-16 アプリの表示の枠が縮んでいる（画面874に対して表示770）ときは余白を足さない
    ctx=await b.new_context(viewport={'width':402,'height':770},screen={'width':402,'height':874});pg=await ctx.new_page()
    await ctx.add_init_script("window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'ios',Plugins:{}}")
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/');await pg.wait_for_timeout(1000)
    r=await pg.evaluate("[document.documentElement.classList.contains('insh'),getComputedStyle(document.getElementById('ck')).paddingTop].join(';')");await ctx.close();return r
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    a,c,d,e1=await run(b,True)
    print('OK appPortrait' if a['pt']!='2px' else 'NG appPortrait %s'%a)
    print('OK appLandscape' if c['cl'] and c['pt']=='2px' and c['pb']=='2px' else 'NG appLandscape %s'%c)
    print('OK appBack' if d['pt']!='2px' else 'NG appBack %s'%d)
    a2,c2,d2,e2=await run(b,False)
    print('OK webUntouched' if not c2['cl'] else 'NG webUntouched %s'%c2)   # ブラウザ版はこれまで通り
    r=await shrunk(b);print('OK appShrunk' if r=='true;4px' else 'NG appShrunk %s'%r)
    print('# 2026-12-16 縦横の余白は CSS の向き判定で切り替える（向きを変えた直後に幅・高さが古いまま読めても横向きに縦の余白が付かない）');print('ERR',(e1+e2)[:2]);await b.close()
asyncio.run(main())
