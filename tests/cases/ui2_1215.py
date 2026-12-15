import os,asyncio
# 2026-12-15 総司令「メニューを理想の形に」②：設定は画面の半分（もう半分は地図）・大きなボタン・感覚ごとの見方・お気に入りは専用の画面
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def run(p,vw,vh,shot):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':vw,'height':vh})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("document.getElementById('b-set').click()");await pg.wait_for_timeout(300)
    r=await pg.evaluate("(()=>{const s=document.querySelector('#sh-set>.shin').getBoundingClientRect(),c={height:Math.max(0,...[...document.querySelectorAll('#sh-set .chk')].map(e=>e.getBoundingClientRect().height))};return [Math.round(s.width),Math.round(s.height),Math.round(s.top),Math.round(c.height),innerWidth,innerHeight]})()")
    await pg.screenshot(path=shot)
    await pg.evaluate("document.querySelector('#set-rooms [data-room=s-snd]').click()");await pg.wait_for_timeout(100)
    sn=await pg.evaluate("[...document.querySelectorAll('#sh-set .sblk')].filter(b=>!b.hidden).map(b=>(b.querySelector('h3')||{}).textContent).join('|')+' / '+[...document.querySelectorAll('#set-quick button')].map(b=>b.textContent).join('|')")
    await pg.evaluate("document.querySelector('#set-rooms [data-room=s-tch]').click()");tc=await pg.evaluate("document.getElementById('set-quick').textContent")
    await pg.evaluate("document.querySelector('#sh-set [data-close]').click()")
    await pg.evaluate("document.getElementById('favq').click()");await pg.wait_for_timeout(200)
    fv=await pg.evaluate("[!document.getElementById('sh-fav').hidden,!!document.querySelector('#sh-fav #f-list'),!!document.querySelector('#sh-fav #f-here'),!!document.querySelector('#sh-fav #c-edit'),!document.querySelector('#sh-dest #f-list')].join(',')")
    await b.close();return r,sn,tc,fv,errs
async def main():
  async with async_playwright() as p:
    r1,sn,tc,fv,e1=await run(p,390,844,'/tmp/ui2p.png');r2,_,_,_,e2=await run(p,874,402,'/tmp/ui2l.png')
    half=abs(r1[1]-r1[5]*0.54)<20 and r1[0]==r1[4] and abs(r2[0]-r2[4]/2)<4 and r2[1]==r2[5]
    print('OK setHalf' if half and r1[3]>=48 else 'NG setHalf %s %s'%(r1,r2))
    print('OK setSense' if '音の出し方' in sn and 'OneDrive' not in sn and '音声' in sn and 'バイブ' in tc else 'NG setSense %s %s'%(sn,tc))
    print('OK favSheet' if fv=='true,true,true,true,true' else 'NG favSheet %s'%fv)
    print('ERR',(e1+e2)[:3])
asyncio.run(main())
