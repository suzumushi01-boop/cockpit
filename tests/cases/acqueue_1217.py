import os,asyncio
# 2026-12-17 総司令「飛行機の読み上げの途中で切られて、次の飛行機が始まる。最後まで読ませて」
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
    await pg.route('**/*',route)
    await pg.add_init_script("window.__sp=[];window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'ios',Plugins:{TextToSpeech:{speak:o=>{window.__sp.push(o.queueStrategy+':'+o.text.slice(0,6));return Promise.resolve()},stop:()=>Promise.resolve(),getSupportedVoices:()=>Promise.resolve({voices:[]})}}};localStorage.setItem('cockpitnav',JSON.stringify({voice:true,course:'full'}))")
    await pg.goto('https://app/');await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("window.__sp=[];acOut('全日空 84便、新千歳発 羽田行き');acOut('日本航空 516便、羽田発 新千歳行き')")
    r=await pg.evaluate("window.__sp.join('|')")
    print('OK acQueued' if r=='1:全日空 84|1:日本航空 5' else 'NG acQueued %s'%r)
    await pg.evaluate("window.__sp=[];say('次の交差点を右です')")
    r=await pg.evaluate("window.__sp.join('|')")
    print('OK navFlush' if r=='0:次の交差点を' else 'NG navFlush %s'%r)
    await pg.evaluate("window.__sayUntil=Date.now()+60000;window.__sp=[];acOut('スカイマーク 723便')")
    r=await pg.evaluate("window.__sp.length")
    print('OK acSkipStale' if r==0 else 'NG acSkipStale %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
