import os,asyncio
# 2026-12-15 総司令「フルコースとライトコース・中身もアレンジ」「強制音消し」「歩き・電車は音ありと文字だけ」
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
    T="(c,t)=>{window.__vLog=[];__qa.sayT2(t,c);return __vLog.join(',')}"
    f=await pg.evaluate("[['ac','飛行機'],['nav','右です']].map(([c,t])=>{window.__vLog=[];__qa.sayT2(t,c);return __vLog.join(',')}).join('|')")
    await pg.evaluate("__qa.setCourse('light',true)")
    l=await pg.evaluate("[['ac','飛行機'],['nav','右です'],['wx','雨']].map(([c,t])=>{window.__vLog=[];__qa.sayT2(t,c);return __vLog.join(',')}).join('|')")
    await pg.evaluate("document.querySelector('[data-lt=ac]').click()")
    l2=await pg.evaluate("(()=>{window.__vLog=[];__qa.sayT2('飛行機','ac');return __vLog.join(',')})()")
    print('OK course' if f=='ja:飛行機|ja:右です' and l=='blk:飛行機|ja:右です|blk:雨' and l2=='ja:飛行機' and await pg.evaluate("document.getElementById('b-crs').textContent")=='音 ライト' else 'NG course %s %s %s'%(f,l,l2))
    await pg.click('#b-mute');m=await pg.evaluate("(()=>{window.__vLog=[];__qa.sayT2('右です','nav');return [__vLog.join(','),document.getElementById('b-mute').classList.contains('on')].join('|')})()")
    await pg.click('#b-mute');m2=await pg.evaluate("(()=>{window.__vLog=[];__qa.sayT2('右です','nav');return __vLog.join(',')})()")
    print('OK mute' if m=='blk:右です|true' and m2=='ja:右です' else 'NG mute %s %s'%(m,m2))
    await pg.evaluate("__qa.setCourse('full',true);__qa.prefQ.walk=true;__qa.prefQ.walkTxt=true")
    w=await pg.evaluate("(()=>{window.__vLog=[];__qa.sayT2('信号です','nav');return __vLog.join(',')})()")
    await pg.evaluate("__qa.prefQ.walkTxt=false");w2=await pg.evaluate("(()=>{window.__vLog=[];__qa.sayT2('信号です','nav');return __vLog.join(',')})()")
    await pg.evaluate("__qa.prefQ.walk=false")
    print('OK txtOnly' if w=='blk:信号です' and w2=='ja:信号です' else 'NG txtOnly %s %s'%(w,w2))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
