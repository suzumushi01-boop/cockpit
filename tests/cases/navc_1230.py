import os,asyncio
# 2026-12-30 総司令「ナビの案内中は、後何分・到着予定時刻・後何キロ・ルート再探索のカードを、地図が見づらくならないように」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    a=await E("""(()=>{__qa.navCard({cum:[0,50000],nav:{dur:3000,delay:300,dest:{name:'お墓 入口'},route:'高速'},r:{name:'お墓 入口'}},'↱ 300m先 右折 国道6号',40000);const c=document.getElementById('navc'),r=c.getBoundingClientRect(),n=document.getElementById('nd').getBoundingClientRect();
      return{t:c.textContent,vis:!c.hidden,btn:!!c.querySelector('.nc-rr'),w:r.width/n.width,top:r.top-n.top}})()""")
    print('OK card' if a['vis'] and '右折' in a['t'] and '40' in a['t'] and '約40分' in a['t'] and '着' in a['t'] and '渋滞+5分' in a['t'] and a['btn'] and a['w']<0.6 and a['top']<20 else 'NG card %s'%a)
    await E("document.querySelector('#navc .nc1').click()");await E("__qa.navCard({cum:[0,50000],nav:{dur:3000,delay:300,dest:{name:'お墓 入口'},route:'高速'},r:{name:'お墓 入口'}},'↱ 300m先 右折 国道6号',40000)")
    o=await E("(document.querySelector('#navc .nc3')||{}).textContent||''")
    print('OK cardOpen' if 'お墓 入口' in o and '高速' in o else 'NG cardOpen %s'%o)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
