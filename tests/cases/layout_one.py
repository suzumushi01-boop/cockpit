import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-01 総司令の希望：縦向き・横向きそれぞれで「2画面（大地図＋小地図）」か「1画面（大地図だけ）」を選べる
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':402,'height':874});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    S=lambda:pg.evaluate("(()=>{const p=document.querySelector('.pfd'),n=document.getElementById('nd');return{pfd:p.getBoundingClientRect().height>0,nd:Math.round(n.getBoundingClientRect().height),ndw:Math.round(n.getBoundingClientRect().width),vh:innerHeight,vw:innerWidth,btn:document.getElementById('b-lay').textContent}})()")
    a=await S()
    await pg.evaluate("document.getElementById('b-lay').click()");await pg.wait_for_timeout(900);c=await S()
    print('OK portraitTwo' if a['pfd'] and a['btn']=='画面 2' else 'NG portraitTwo %s'%a)
    print('OK portraitOne' if not c['pfd'] and c['nd']>a['nd']+200 and c['btn']=='画面 1' else 'NG portraitOne %s %s'%(a,c))
    await pg.set_viewport_size({'width':874,'height':402});await pg.wait_for_timeout(900);d=await S()
    print('OK landscapeKeepsOwn' if d['pfd'] and d['btn']=='画面 2' else 'NG landscapeKeepsOwn %s'%d)   # 横向きは横向きの選び方（まだ2画面）
    await pg.evaluate("(e=>{e.value='1';e.dispatchEvent(new Event('change'))})(document.getElementById('lay-l'))");await pg.wait_for_timeout(900);e=await S()
    print('OK landscapeOne' if not e['pfd'] and e['ndw']>=e['vw']-40 else 'NG landscapeOne %s'%e)
    await pg.set_viewport_size({'width':402,'height':874});await pg.wait_for_timeout(900);f=await S()
    pr=await pg.evaluate("(p=>[p.layoutP,p.layoutL])(JSON.parse(localStorage.getItem('cockpitnav')))")
    print('OK remembered' if not f['pfd'] and pr==['1','1'] else 'NG remembered %s %s'%(f,pr))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
