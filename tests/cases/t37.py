import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def run(p,init):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402},screen={'width':402,'height':874},user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148')
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(init))
    await pg.goto('https://app/');await pg.wait_for_timeout(800);await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(800)
    r=await pg.evaluate("(()=>{const c=document.getElementById('ck'),s=getComputedStyle(c);return{fix:document.documentElement.classList.contains('fixins'),pl:parseFloat(s.paddingLeft),pr:parseFloat(s.paddingRight),pb:parseFloat(s.paddingBottom)}})()")
    await b.close();return r,errs
async def main():
  async with async_playwright() as p:
    r,e=await run(p,{});print('edge',r)
    print('OK edgeWide' if not r['fix'] and r['pl']<=30 and r['pr']<=30 and r['pb']<=4 else 'NG edgeWide')
    r2,e2=await run(p,{'edge':False});print('off',r2)
    print('OK oldKept' if r2['fix'] and r2['pl']==48 else 'NG oldKept')
    print('ERR',(e+e2)[:2])
asyncio.run(main())
