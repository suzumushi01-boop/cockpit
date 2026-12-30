import os,asyncio
# 2026-12-16 総司令「矢印を押しても反応がない。左の列でも真ん中の列でも並べ替えられて、矢印で順番を変えられるといい」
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
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("document.getElementById('b-menued').click()");await pg.wait_for_timeout(300)
    rows="[...document.querySelectorAll('#mn-items [data-mrow]')].map(e=>e.dataset.mrow)"
    R=await pg.evaluate(rows)
    # 置き場所の順：最初は 道路▸案内 の先頭（目的地、2026-12-30 足した ★ お気に入り一覧、2026-12-21 足した 🗓 運行予定）
    print('OK placeOrder' if R[:3]==['#b-dest','#b-favl','#b-plan'] else 'NG placeOrder %s'%R[:4])
    await pg.evaluate("document.querySelector('#mn-items [data-id=\"#b-dest\"]').click()");await pg.wait_for_timeout(300)
    R2=await pg.evaluate(rows);m=await pg.evaluate("document.getElementById('msg')?document.getElementById('msg').textContent:''")
    U=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=u0] [data-mk]')].slice(0,2).map(e=>e.dataset.mk).join(',')")
    print('OK arrowMoves' if R2[:2]==['#b-favl','#b-dest'] and U=='#b-favl,#b-dest' else 'NG arrowMoves %s %s'%(R2[:3],U))
    # グループの端で ▼ → となりのグループの先頭へ
    await pg.evaluate("document.querySelector('#mn-items [data-id=\"#b-crs\"]').click()");await pg.wait_for_timeout(300)
    g=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=u0]>*')].map(e=>e.dataset.mk||'|'+e.textContent).join(',')")
    print('OK crossGroup' if ',|地図に,#b-crs,' in g else 'NG crossGroup %s'%g[:300])
    await pg.evaluate("document.getElementById('mn-sn').click()");await pg.wait_for_timeout(200)
    N=await pg.evaluate("[...document.querySelectorAll('#mn-items [data-mrow] span')].map(e=>e.firstChild.textContent)")
    await pg.evaluate("document.getElementById('mn-sn').click()");await pg.wait_for_timeout(200)
    N2=await pg.evaluate("[...document.querySelectorAll('#mn-items [data-mrow] span')].map(e=>e.firstChild.textContent)")
    lab=await pg.evaluate("[...document.querySelectorAll('#mn-items [data-mrow]')].find(e=>e.dataset.mrow==='#b-acst').querySelector('span').firstChild.textContent")
    print('OK nameSort' if len(N)>20 and N2==N[::-1] and N!=[x for x in R] and lab=='📡 飛行機の取得状況' else 'NG nameSort %s %s'%(N[:4],lab))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
