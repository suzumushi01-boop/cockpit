import os,asyncio
# 2026-12-30 総司令「2画面では、大小の画面でメニューにアクセスできるように。右上のメニューボタンがさわれないから左に寄せて」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{const w=document.getElementById('mwrap');if(getComputedStyle(w).display==='none'||w.hidden)document.getElementById('b-lay2').click()})()");await pg.wait_for_timeout(500)
    a=await E("(()=>{const w=document.getElementById('mwrap').getBoundingClientRect(),m=document.getElementById('b-rmenum'),r=m.getBoundingClientRect();return[r.width>30&&r.left>=w.left-1&&r.right<=w.right+1&&r.top>=w.top-1&&r.bottom<=w.bottom+1,getComputedStyle(m).display]})()")
    await E("document.getElementById('b-rmenum').click()");await pg.wait_for_timeout(300)
    o=await E("[!document.getElementById('rmenu').hidden,__qa.edMap?__qa.edMap():'']")
    print('OK miniMenu' if a[0] and o[0] else 'NG miniMenu %s %s'%(a,o))
    h=await E("(()=>{const m=document.getElementById('b-menu').getBoundingClientRect(),l=document.getElementById('b-lay2').getBoundingClientRect();return[m.right<l.left,m.right<=innerWidth-8,l.right<=innerWidth]})()")
    print('OK menuLeft' if all(h) else 'NG menuLeft %s'%h)
    # 12/30 iPhone 11 Pro（横812・左右の角44px）：時刻の帯を縮めて、2画面ボタンが見えること
    await E("document.documentElement.classList.add('fsx')");await pg.set_viewport_size({'width':724,'height':375});await pg.wait_for_timeout(500);await E("(()=>{try{annFit()}catch(e){}})()")
    n=await E("(()=>{const l=document.getElementById('b-lay2').getBoundingClientRect(),a=document.querySelector('.ann').getBoundingClientRect();return[Math.round(l.right),Math.round(a.right),l.width>20]})()")
    print('OK narrowFits' if n[2] and n[0]<=n[1]+1 and n[0]<=724 else 'NG narrowFits %s'%n)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
