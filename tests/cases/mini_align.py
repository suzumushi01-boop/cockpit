import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 回帰（2026-12-01 総司令の報告）：横向きで小地図をパネルいっぱいに敷いたとき、Leaflet（航跡・目印）だけ下にずらし、ベクトル地図はずらしていなかったので、走行履歴が海に浮いていた
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox','--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    res=[]
    for name,w,h in [('横向き',1218,563),('縦向き',402,874)]:
      pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        if 'maplibre-gl.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1500)
      try:await pg.click('#go',timeout=2000)
      except Exception:pass
      await pg.wait_for_timeout(1500)
      r=await pg.evaluate("""(()=>{const w=document.getElementById('mwrap'),m=document.getElementById('mmap'),v=w.querySelector('.vbase');if(!v)return null;v.hidden=false;v.style.display='block';v.style.visibility='visible';const c=e=>{const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]};
        return {moff:parseFloat(getComputedStyle(w).getPropertyValue('--moff'))||0,mmap:c(m),vbase:c(v)}})()""")
      res.append((name,r,errs[:1]))
    land=res[0][1];port=res[1][1]
    ok=lambda r:r and abs(r['mmap'][0]-r['vbase'][0])<=1 and abs(r['mmap'][1]-r['vbase'][1])<=1
    print('OK landscapeAligned' if ok(land) and land['moff']>0 else 'NG landscapeAligned %s'%land)
    print('OK portraitAligned' if ok(port) else 'NG portraitAligned %s'%port)
    print('ERR',[x for _,_,e in res for x in e][:2]);await b.close()
asyncio.run(main())
