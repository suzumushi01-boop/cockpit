import os,asyncio
# 2026-12-15 総司令「設定のUIを1から整理し直す。今ある機能はどれも温存」：6つの部屋＋検索窓＋すぐ切り替え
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
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    await pg.evaluate("document.getElementById('b-set').click()");await pg.wait_for_timeout(300)
    R={}
    for k in ['map','nav','snd','lay','air','data']:
      await pg.evaluate(f"document.querySelector('#set-rooms [data-room={k}]').click()");await pg.wait_for_timeout(100)
      R[k]=await pg.evaluate("[[...document.querySelectorAll('#set-quick button')].map(b=>b.textContent).join('|'),[...document.querySelectorAll('#sh-set .sblk')].filter(b=>!b.hidden).map(b=>(b.querySelector('h3')||{}).textContent).join('|')]")
    ok=('方向板' in R['map'][0] and '画面の分け方' in R['map'][1] and '目的地' in R['nav'][0] and '渋滞情報' in R['nav'][1] and '音の出し方' in R['snd'][1] and '洪水' in R['lay'][0] and '空港の発着' in R['air'][0] and 'OneDrive' in R['data'][1])
    print('OK setRooms' if ok else 'NG setRooms %s'%R)
    n0=await pg.evaluate("document.querySelectorAll('#sh-set .sblk').length")
    await pg.fill('#set-q','渋滞');await pg.wait_for_timeout(200)
    q=await pg.evaluate("[[...document.querySelectorAll('#set-quick button')].map(b=>b.textContent).join('|'),[...document.querySelectorAll('#sh-set .sblk')].filter(b=>!b.hidden).map(b=>(b.querySelector('h3')||{}).textContent).join('|')]")
    print('OK setSearch' if '渋滞' in q[0] and '渋滞情報' in q[1] and 'OneDrive' not in q[1] else 'NG setSearch %s'%q)
    await pg.fill('#set-q','');await pg.evaluate("document.querySelector('#set-rooms [data-room=map]').click()")
    t0=await pg.evaluate("document.getElementById('b-rose').textContent");await pg.evaluate("document.querySelector('#set-quick [data-pxq=\"#b-rose\"]').click()");await pg.wait_for_timeout(200)
    t1=await pg.evaluate("[document.getElementById('b-rose').textContent,document.querySelector('#set-quick [data-pxq=\"#b-rose\"]').textContent]")
    print('OK setProxy' if t0!=t1[0] and t1[0]==t1[1] and n0>=14 else 'NG setProxy %s %s %s'%(t0,t1,n0))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
