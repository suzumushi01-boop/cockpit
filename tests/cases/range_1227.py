import os,asyncio
# 2026-12-27 総司令「スライドが固まって動かない」：指でスライダーを動かすと値が変わる（写真の明るさ）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    r=await E("""(async()=>{const s=document.getElementById('sh-set');s.hidden=false;const el=document.getElementById('sg-ph');el.scrollIntoView();await new Promise(r=>setTimeout(r,100));
     const q=el.getBoundingClientRect(),y=q.top+q.height/2,P=(t,x)=>el.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,pointerType:'touch',pointerId:7,isPrimary:true,clientX:x,clientY:y}));
     const v0=el.value;P('pointerdown',q.left+12+(q.width-24)*0.0);const v1=el.value;P('pointermove',q.left+12+(q.width-24)*0.5);const v2=el.value;P('pointermove',q.left+q.width);P('pointerup',q.left+q.width);
     return{v0,v1,v2,v3:el.value,txt:document.getElementById('sg-phv').textContent,pref:__qa.pref().sgPh}})()""")
    print('OK rangeDrag' if r['v1']=='40' and r['v2']=='70' and r['v3']=='100' and r['txt']=='100%' else 'NG rangeDrag %s'%r)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
