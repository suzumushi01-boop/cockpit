import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox']);errs=[]
    for (w,h,n) in [(874,402,'land'),(402,874,'port')]:
      pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route)
      await pg.goto('https://app/');await pg.wait_for_timeout(600);await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(1500)
      r=await pg.evaluate("""(()=>{const p=document.querySelector('.pfd').getBoundingClientRect(),m=document.getElementById('mwrap').getBoundingClientRect(),mm=document.getElementById('mmap').getBoundingClientRect(),cs=getComputedStyle(document.getElementById('mwrap'));
        return{gap:Math.max(Math.abs(p.left-m.left),Math.abs(p.top-m.top),Math.abs(p.right-m.right),Math.abs(p.bottom-m.bottom)),mtop:parseFloat(cs.getPropertyValue('--mtop')),cy:(mm.top+mm.bottom)/2-m.top,h:m.height,
          cover:mm.left<=m.left&&mm.right>=m.right&&mm.top<=m.top&&mm.bottom>=m.bottom}})()""")
      print(n,r)
      if n=='land':print('OK landFull' if r['gap']<=2 and r['mtop']>40 and abs(r['cy']-(r['mtop']+r['h'])/2)<=3 and r['cover'] else 'NG landFull')
      else:print('OK portFull' if r['gap']<=2 and r['cover'] else 'NG portFull')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
