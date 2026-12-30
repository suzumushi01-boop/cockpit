import os,asyncio
# 2026-12-31 総司令「フリーワードで、大きな地図の方を航空地図と道路、施設表示にして、と話しかけたらアプリが応えるように」「くろちゃんに送って」で記録をコピー
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    await E("window.__said=[];const o=window.speechSynthesis&&speechSynthesis.speak;")
    r=await E("(()=>{const r=__qa.runCmdQ('大きな地図の方を航空地図と道路、施設表示にして');return[r,__qa.viewCfg('big').base,__qa.pref().poi.on]})()")
    print('OK bigAerialPoi' if r==[1,'航空写真＋道路',True] else 'NG bigAerialPoi %s'%r)
    r2=await E("(()=>{const m0=__qa.viewCfg('mini').base;const r=__qa.runCmdQ('小さい地図を地形にして北を上にして雨雲を出して');const c=__qa.viewCfg('mini');return[r,c.base,c.hup,c.wx.rain,__qa.viewCfg('big').base]})()")
    print('OK miniMulti' if r2==[1,'地形',False,True,'航空写真＋道路'] else 'NG miniMulti %s'%r2)
    r3=await E("(()=>{__qa.runCmdQ('大きな地図の施設を消して');return __qa.pref().poi.on})()")
    print('OK poiOff' if r3 is False else 'NG poiOff %s'%r3)
    r4=await E("(()=>{const r=__qa.runCmdQ('地図を航空写真にして');return[r,__qa.viewCfg('big').base]})()")
    print('OK plainBase' if r4==[1,'航空写真'] else 'NG plainBase %s'%r4)
    await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='https://app')
    s=await E("(async()=>{__qa.pref().vc='常時';__qa.vQuickQ(['メモ テスト'],false);__qa.vQuickQ(['くろちゃんに送って'],false);await new Promise(r=>setTimeout(r,400));let t='';try{t=await navigator.clipboard.readText()}catch(e){t='ERR '+e}return[t.includes('診断と記録'),t.includes('テスト'),__qa.pref().dgPend]})()")
    print('OK sendCopy' if (s[0] and s[1]) or s[2] is True else 'NG sendCopy %s'%s)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
