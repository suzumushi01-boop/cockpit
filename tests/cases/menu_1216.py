import os,asyncio
# 2026-12-16 総司令「道路・鉄道・飛行機・天気・その他に整理」「メニューを自由にアレンジ（全機能一覧から第1・2・3階層に）」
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
    vis="[...document.querySelectorAll('.tabs button')].filter(b=>b.offsetParent).map(b=>b.textContent).join(',')"
    t=await pg.evaluate(vis)
    await pg.click('.tabs [data-pg=u0]');await pg.wait_for_timeout(200)
    L=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=u0]>*')].map(e=>e.textContent).join('|')")
    r0=await pg.evaluate("document.getElementById('b-reg').textContent");await pg.evaluate("""k=>{const b=document.querySelector('.bsc .pg.on [data-mk="'+k+'"]'),h=b&&document.querySelector('#bgs [data-mgs="'+b.dataset.mg+'"]');if(h)h.click()}""",'#b-reg');await pg.click('.pg[data-p=u0] [data-mk=\"#b-reg\"]');await pg.wait_for_timeout(1700)
    r1=await pg.evaluate("[document.getElementById('b-reg').textContent,document.querySelector('.pg[data-p=u0] [data-mk=\"#b-reg\"]').textContent]")
    print('OK menuDefault' if t=='道路,鉄道,飛行機,天気,その他' and '案内' in L and '目的地' in L and r0!=r1[0] and r1[0]==r1[1] else 'NG menuDefault %s %s %s %s'%(t,L[:80],r0,r1))
    await pg.click('.tabs [data-pg=u4]');await pg.wait_for_timeout(200)
    await pg.evaluate("""k=>{const b=document.querySelector('.bsc .pg.on [data-mk="'+k+'"]'),h=b&&document.querySelector('#bgs [data-mgs="'+b.dataset.mg+'"]');if(h)h.click()}""",'#b-menued');await pg.click('.pg[data-p=u4] [data-mk=\"#b-menued\"]');await pg.wait_for_timeout(300)
    await pg.select_option('[data-mv=\"#b-reg\"]','2.0');await pg.wait_for_timeout(300)
    a=await pg.evaluate("[!!document.querySelector('.pg[data-p=u2] [data-mk=\"#b-reg\"]'),!!document.querySelector('.pg[data-p=u0] [data-mk=\"#b-reg\"]')].join(',')")
    await pg.fill('[data-tn=\"1\"]','電車');await pg.dispatch_event('[data-tn=\"1\"]','change');await pg.wait_for_timeout(200)
    t2=await pg.evaluate(vis)
    await pg.evaluate("document.querySelector('#mn-ta').click()");await pg.wait_for_timeout(200);t3=await pg.evaluate(vis)
    print('OK menuEdit' if a=='true,false' and t2.split(',')[1]=='電車' and t3.endswith('新しいタブ') else 'NG menuEdit %s %s %s'%(a,t2,t3))
    await pg.evaluate("document.getElementById('mn-classic').click()");await pg.wait_for_timeout(200);t4=await pg.evaluate(vis)
    await pg.evaluate("document.getElementById('mn-def').click()");await pg.wait_for_timeout(200);t5=await pg.evaluate(vis)
    n=await pg.evaluate("document.querySelectorAll('.bsc .pg[data-p^=u] [data-mk]').length")
    print('OK menuReset' if t4.startswith('クルマ,空,') and t5=='道路,鉄道,飛行機,天気,その他' and n>=80 else 'NG menuReset %s %s %s'%(t4,t5,n))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
