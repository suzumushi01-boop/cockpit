import os,asyncio
# 2026-12-15 総司令「地図の縮尺はいつも大小の画面から出来るように」：大地図・小地図それぞれの左下に －／＋
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(500)
    Zb="__qa.poiMap().getZoom()";Zm="__qa.miniMap().getZoom()"
    b0,m0=await pg.evaluate(Zb),await pg.evaluate(Zm)
    await pg.click('#nd .zbx [data-zd="1"]');await pg.click('#mwrap .zbx [data-zd="-1"]');await pg.wait_for_timeout(1500)
    b1,m1=await pg.evaluate(Zb),await pg.evaluate(Zm)
    await pg.screenshot(path='/tmp/zb_l.png')
    print('OK zoomBtns' if b1==min(18,b0+1) and m1==max(5,m0-1) else 'NG zoomBtns %s>%s %s>%s'%(b0,b1,m0,m1))
    await pg.set_viewport_size({'width':390,'height':844});await pg.wait_for_timeout(500)
    vis=await pg.evaluate("(()=>{const r=document.querySelector('#nd .zbx').getBoundingClientRect();return r.width>0&&r.bottom<=innerHeight})()")
    await pg.screenshot(path='/tmp/zb_p.png')
    print('OK zoomPort' if vis else 'NG zoomPort')
    await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(1200)
    o=await pg.evaluate("""(()=>{const z=document.querySelector('#nd .zbx').getBoundingClientRect(),t=document.getElementById('trn').getBoundingClientRect(),k=document.getElementById('back').getBoundingClientRect();
      const ov=(p,q)=>!(p.right<=q.left||q.right<=p.left||p.bottom<=q.top||q.bottom<=p.top);return [ov(z,t),ov(z,k),z.width>0].join(',')})()""")
    print('OK zoomTrain' if o=='false,false,true' else 'NG zoomTrain %s'%o)
    r=await pg.evaluate("['平常どおり運転しています','現在、10分以上の遅れはありません。','人身事故の影響で、運転を見合わせています','車両点検の影響で、一部列車に遅れが出ています','運転見合わせは ありません'].map(__qa.odLv).join('')")
    print('OK odLv' if r=='00210' else 'NG odLv %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
