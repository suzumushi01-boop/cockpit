import os,asyncio
# 2027-01-01 総司令「管制の無線（LiveATC）のボタンを日本版にも」：🎧 で9空港のリンクが出る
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
    r=await E("(()=>{const d=document.getElementById('atc-l'),h0=d.style.display;document.getElementById('b-atc').click();const h1=d.style.display;const a=[...d.querySelectorAll('a')].map(x=>x.href.split('=')[1]);document.getElementById('b-atc').click();return[h0,h1,d.style.display,a.join(',')]})()")
    print('OK atc' if r[0]=='none' and r[1]=='flex' and r[2]=='none' and r[3]=='RJTT,RJAA,RJOO,RJBB,RJGG,RJCC,KLAX,KJFK' else 'NG atc %s'%r)
    m=await E("__qa.atcMenuQ()")
    print('OK atcMenu' if m[0]=='#b-acradio' and m[1] and m[2]=='none' and m[3]==1 and m[4]==1 else 'NG atcMenu %s'%m)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
