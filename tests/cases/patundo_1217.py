import os,asyncio,json
# 2026-12-17 総司令「間違えて違うボタンを押してしまった。前に戻せるといい」：上書きと呼び出しを「↶ 元に戻す」で戻す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('cockpitnav',JSON.stringify({acDR:46}));localStorage.setItem('cockpitnav-pat',JSON.stringify([{name:'通常',t:1,p:{acDR:46}},null,null,{name:'職場ビュー',t:2,p:{acDR:300}}]))}")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=pg.evaluate
    await J("document.getElementById('b-pat').click()")
    # ④を間違えて上書き → 元に戻す
    await J("document.querySelector('[data-psave=\"3\"]').click()")
    u=await J("document.getElementById('pat-undo').textContent")
    await J("document.querySelector('[data-pundo]').click()")
    r=await J("(a=>[a[3].name,a[3].p.acDR].join(';'))(JSON.parse(localStorage.getItem('cockpitnav-pat')))")
    print('OK undoSave' if '④を上書きする前' in u and '職場ビュー' in u and r=='職場ビュー;300' else 'NG undoSave %s %s'%(u,r))
    # ④を間違えて呼び出す → 元に戻す（読み込み直し）
    await J("document.querySelector('[data-pload=\"3\"]').click()");await pg.wait_for_timeout(1500)
    v1=await J("JSON.parse(localStorage.getItem('cockpitnav')).acDR")
    await J("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await J("document.getElementById('b-pat').click()")
    u=await J("document.getElementById('pat-undo').textContent")
    await J("document.querySelector('[data-pundo]').click()");await pg.wait_for_timeout(1500)
    v2=await J("JSON.parse(localStorage.getItem('cockpitnav')).acDR")
    print('OK undoLoad' if v1==300 and v2==46 and '呼び出す」の前' in u else 'NG undoLoad %s %s %s'%(v1,v2,u))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
