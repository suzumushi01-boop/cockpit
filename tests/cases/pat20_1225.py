import os,asyncio
# 2026-12-25 総司令「パターンを20まで増やして」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000);E=pg.evaluate
    await E("document.getElementById('b-pat').click()");await pg.wait_for_timeout(200)
    n=await E("document.querySelectorAll('#pat-list .patr').length");last=await E("document.querySelector('#pat-list .patr:last-child b').textContent")
    ttl=await E("document.querySelector('#sh-pat header b').textContent")
    print('OK twenty' if n==20 and last=='⑳' and '⑳' in ttl else 'NG twenty %s %s %s'%(n,last,ttl))
    await E("(()=>{document.querySelector('[data-pn=\"19\"]').value='二十番';document.querySelector('[data-psave=\"19\"]').click()})()")
    a=await E("JSON.parse(localStorage.getItem('cockpitnav-pats')||localStorage.getItem('cockpitnav-pat')||'[]')")
    ok=len(a)==20 and a[19] and a[19]['name']=='二十番'
    can=await E("!document.querySelector('[data-pload=\"19\"]').disabled")
    print('OK save20' if ok and can else 'NG save20 %s %s'%(len(a),can))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
