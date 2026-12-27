import os,asyncio
# 2026-12-27 総司令（iPhone16黒）「一番上のボタンと年月日の表示が重なる」「メニューを非表示にすると上下に黒いエリアが広がる」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':844,'height':390},user_agent=UA);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.add_init_script("""window.__fsN=0;let fe=null;Object.defineProperty(document,'fullscreenElement',{get:()=>fe});Object.defineProperty(document,'fullscreenEnabled',{get:()=>true});
     Element.prototype.requestFullscreen=function(){window.__fsN++;fe=this;setTimeout(()=>document.dispatchEvent(new Event('fullscreenchange')),10);return Promise.resolve()};
     window.__fsExit=()=>{fe=null;document.dispatchEvent(new Event('fullscreenchange'))};""")
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await pg.click('#go');await pg.wait_for_timeout(400)
    a=await E("({n:window.__fsN,fsx:document.documentElement.classList.contains('fsx'),pl:getComputedStyle(document.querySelector('.ann')).paddingLeft})")
    await E("window.__fsExit()");await pg.wait_for_timeout(200)
    c=await E("({fsx:document.documentElement.classList.contains('fsx'),pl:getComputedStyle(document.querySelector('.ann')).paddingLeft})")
    await pg.mouse.click(600,200);await pg.wait_for_timeout(300)
    d=await E("({n:window.__fsN,fsx:document.documentElement.classList.contains('fsx')})")
    ok=a['n']==1 and a['fsx'] and a['pl']=='146px' and not c['fsx'] and c['pl']=='0px' and d['n']==2 and d['fsx']
    print('OK fsRe' if ok else 'NG fsRe %s %s %s'%(a,c,d))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
