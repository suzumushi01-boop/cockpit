import os,asyncio,json
# 2027-01-02 総司令「iPhoneの保存容量」→「移そう」：大きくなる記録を IndexedDB へ写す（元は消さない）・以後はそちらへ書く・元が変わったら写し直す・片付けは2回押し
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
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("""(()=>{window.cnRaw.set('wxdM:2026-11',JSON.stringify({'2026-11-30':{runs:[1,2,3]}}));window.cnRaw.set('wxdM:2026-12',JSON.stringify({'2026-12-31':{h:1}}))})()""")
    await pg.reload();await pg.wait_for_timeout(1200)
    a=await E("""(async()=>{const B=__qa.bigQ();const d=JSON.parse(localStorage.getItem('wxdM:2026-11')||'null');
      localStorage.setItem('wxLog','{"x":1}');B.flush();await new Promise(r=>setTimeout(r,300));
      return[B.ok,!!d&&d['2026-11-30'].runs.length===3,B.on.has('wxdM:2026-12'),window.cnRaw.get('wxLog')===null,window.cnRaw.get('wxdM:2026-11')!==null,typeof __qa.pref==='function']})()""")
    print('OK copy' if all(a) else 'NG copy %s %s'%(a,errs[:2]))
    await pg.reload();await pg.wait_for_timeout(1200)
    c=await E("""(()=>[localStorage.getItem('wxLog'),__qa.bigQ().ok])()""")
    print('OK persist' if c==['{"x":1}',True] else 'NG persist %s'%c)
    await E("""(()=>{window.cnRaw.set('wxdM:2026-11',JSON.stringify({'2026-11-29':{runs:[9]}}))})()""")
    await pg.reload();await pg.wait_for_timeout(1200)
    r=await E("""(()=>{const d=JSON.parse(localStorage.getItem('wxdM:2026-11')||'{}');return!!d['2026-11-29']})()""")
    print('OK recopy' if r else 'NG recopy')
    cl=await E("""(()=>{document.getElementById('b-set').click();const b=document.getElementById('big-clean');const st0=__qa.bigQ().stale().length;b.click();const still=window.cnRaw.get('wxdM:2026-11')!==null;b.click();
      return[st0>=2,still,window.cnRaw.get('wxdM:2026-11')===null,!!JSON.parse(localStorage.getItem('wxdM:2026-11')||'{}')['2026-11-29'],window.cnRaw.get('cockpitnav')!==null]})()""")
    print('OK clean' if all(cl) else 'NG clean %s'%cl)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
