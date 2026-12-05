import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-05 総司令の報告：縦画面で地点を★お気に入りに登録しようとすると、選択の窓が何十回も開いて、最後はルート比較の画面になった
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("(()=>{const n=document.getElementById('nd'),r=n.getBoundingClientRect();n.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}))})()")
    await pg.wait_for_timeout(600)
    # ★お気に入りを押した同じ場所に、続けてタップが届いても（iPhone の二重タップ相当）、選択欄やほかのボタンが反応しない
    hit=await E("""(async()=>{const f=document.getElementById('pin-fav'),r=f.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;f.click();
      await new Promise(z=>setTimeout(z,120));const el=document.elementFromPoint(x,y);if(el){el.click();el.dispatchEvent(new MouseEvent('click',{bubbles:true}))}
      await new Promise(z=>setTimeout(z,50));const p=document.getElementById('pin');return{reg:!!document.getElementById('pin-save'),hidden:p.hidden,rp:!document.getElementById('sh-rp')||document.getElementById('sh-rp').hidden}})()""")
    print('OK noGhost' if hit['reg'] and not hit['hidden'] and hit['rp'] else 'NG noGhost %s'%hit)
    await pg.wait_for_timeout(500)
    await E("document.getElementById('pin-name').value='テスト地点';document.getElementById('pin-save').click()");await pg.wait_for_timeout(300)
    ok=await E("JSON.stringify(localStorage).includes('テスト地点')||[...document.querySelectorAll('#f-list .t')].some(e=>e.textContent.includes('テスト地点'))")
    print('OK saved' if ok else 'NG saved')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
