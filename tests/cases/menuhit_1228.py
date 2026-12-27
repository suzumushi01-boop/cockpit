import os,asyncio
# 2026-12-28 総司令「MENU のボタンが、まだ ＋− の下に入っている（縦2画面・横1画面/2画面）。402×874 で押せるのは約2割・874×402 で約1割」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox']);res=[];errs=[]
    for (w,h,one) in [(402,874,False),(874,402,False),(874,402,True)]:
      pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
      await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(500)
      if one: await pg.evaluate("document.body.classList.add('one')");await pg.wait_for_timeout(300)
      await pg.evaluate("__qa.rmNudge()")
      r=await pg.evaluate("""(()=>{const b=document.getElementById('b-rmenu'),q=b.getBoundingClientRect(),cx=q.left+q.width/2,cy=q.top+q.height/2,rr=q.width/2-3;let ok=0,n=0;
        for(let x=q.left;x<q.right;x+=3)for(let y=q.top;y<q.bottom;y+=3){if(Math.hypot(x-cx,y-cy)>rr)continue;n++;const e=document.elementFromPoint(x,y);if(e&&(e===b||b.contains(e)))ok++}return Math.round(ok*100/n)})()""")
      res.append(r)
    print('OK menuHit' if all(x>=95 for x in res) else 'NG menuHit %s'%res)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
