import os,asyncio
# 2026-12-15 総司令「メニューを理想の形に」①：上に乗り方［🚗🚶🚃📻］、下は［いまの乗り方］［重ねる］［地図］［設定］、◀▶は1ページずつ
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
    await pg.evaluate("document.getElementById('mn-classic').click()");await pg.wait_for_timeout(200)   # この検査は前の並び（クルマ・空・重ねる・地図・設定）で確かめる
    vis="[...document.querySelectorAll('.tabs button')].filter(b=>b.offsetParent).map(b=>b.textContent).join(',')"
    t0=await pg.evaluate(vis)
    await pg.click('#modeseg [data-mode=car]');await pg.click('#modepop [data-mp=walk]');await pg.wait_for_timeout(300);t1=await pg.evaluate(vis);w=await pg.evaluate("__qa.curMode()+','+document.querySelector('.pg.on').dataset.p")
    await pg.click('#modeseg [data-mode=walk]');await pg.click('#modepop [data-mp=radio]');await pg.wait_for_timeout(300);t2=await pg.evaluate(vis);r=await pg.evaluate("__qa.curMode()+','+document.querySelector('.pg.on').dataset.p")
    await pg.click('#modeseg [data-mode=radio]');await pg.click('#modepop [data-mp=car]');await pg.wait_for_timeout(300);c=await pg.evaluate("__qa.curMode()+','+document.querySelector('.pg.on').dataset.p")
    ok=t0=='クルマ,空,重ねる,地図,設定' and t2.startswith('📻 ラジオ,重ねる') and t1.startswith('徒歩,') and w=='walk,walk' and t2.startswith('📻 ラジオ,') and r=='radio,sky' and c=='car,nav'
    print('OK modeSeg' if ok else 'NG modeSeg %s|%s|%s|%s|%s|%s'%(t0,t1,w,t2,r,c))
    await pg.click('.tabs [data-pg=lay]');await pg.wait_for_timeout(200)
    L=await pg.evaluate("[...document.querySelectorAll('#pg-lay > *')].map(e=>e.textContent).join('|')")
    t0=await pg.evaluate("document.getElementById('b-reg').textContent");await pg.evaluate("document.querySelector('#pg-lay [data-lay=\"#b-reg\"]').click()");await pg.wait_for_timeout(1700)
    t1=await pg.evaluate("[document.getElementById('b-reg').textContent,document.querySelector('#pg-lay [data-lay=\"#b-reg\"]').textContent]")
    print('OK layPage' if all(k in L for k in ['道路','天気','災害','交通','記録','規制','洪水','積雪','Gマップ']) and t0!=t1[0] and t1[0]==t1[1] else 'NG layPage %s %s %s'%(L,t0,t1))
    n=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=nav] button')].map(b=>b.textContent).join('|')");y=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=sys] button')].map(b=>b.textContent).join('|')")
    print('OK moved' if '制限速度' in n and '速度コール' in n and '履歴' in y else 'NG moved %s / %s'%(n,y))
    x0=await pg.evaluate("document.querySelector('.bsc').scrollLeft");await pg.click('#bsr');await pg.wait_for_timeout(700)
    x1=await pg.evaluate("(()=>{const sc=document.querySelector('.bsc'),L=sc.getBoundingClientRect().left;const f=[...document.querySelectorAll('#pg-lay > *')].find(e=>e.getBoundingClientRect().right>L+2);return [sc.scrollLeft,Math.round(f.getBoundingClientRect().left-L)]})()")
    print('OK pageStep' if x1[0]>x0 and -6<=x1[1]<=10 else 'NG pageStep %s %s'%(x0,x1))
    await pg.screenshot(path='/tmp/ui1.png')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
