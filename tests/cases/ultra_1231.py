import os,asyncio
# 2026-12-31 07:55 総司令「究極バッテリー節約モード。GPSは手で呼んだ時だけ受信・表示、画面はオフで…」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':402,'height':874},geolocation={'latitude':35.6,'longitude':139.9},permissions=['geolocation']);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{__qa.pref().vc='常時';__qa.vQuickQ(['究極モード'],false)})()");await pg.wait_for_timeout(1800)
    a=await E("(async()=>{let blocked=false;try{await fetch('https://example.com/x')}catch(e){blocked=String(e).includes('究極')}const ov=document.getElementById('ultra');return[__qa.ultraQ(),!ov.hidden,getComputedStyle(ov).backgroundColor,blocked,__qa.pwrNow()]})()")
    print('OK ultraOn' if a[0] and a[1] and a[2]=='rgb(0, 0, 0)' and a[3] and a[4]=='ultra' else 'NG ultraOn %s'%a)
    await E("document.getElementById('ul-fix').click()");await pg.wait_for_timeout(2500)
    f=await E("[document.getElementById('ul-info').textContent,isFinite(__qa.stQ.lat)]")
    print('OK oneFix' if f[1] and '最後の位置' in f[0] else 'NG oneFix %s'%f)
    await E("document.getElementById('ul-off').click()");await pg.wait_for_timeout(1800)
    o=await E("[__qa.ultraQ(),document.getElementById('ultra').hidden,document.body.classList.contains('ultra')]")
    print('OK ultraOff' if o==[False,True,False] else 'NG ultraOff %s'%o)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
