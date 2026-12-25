import os,asyncio,json
# 2026-12-25 総司令「雨と風は別のグラフにしようか。紛らわしくて」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    errs=[];out={}
    for name,init in [('old',"localStorage.setItem('cockpitnav',JSON.stringify({wxShow:['wc-rain','wc-uv']}))"),('off',"localStorage.setItem('cockpitnav',JSON.stringify({wxShow:['wc-dew']}))")]:
      ctx=await b.new_context(viewport={'width':390,'height':844});await ctx.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);"+init+"}");pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
      out[name]=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).wxShow")
      await ctx.close()
    print('OK keepWind' if out['old']==['wc-rain','wc-wind','wc-uv'] else 'NG keepWind %s'%out['old'])
    print('OK noForce' if out['off']==['wc-dew'] else 'NG noForce %s'%out['off'])
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
