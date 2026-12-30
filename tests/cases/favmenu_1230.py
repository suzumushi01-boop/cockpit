import os,asyncio
# 2026-12-30 総司令「メニューから、お気に入りの一覧にすぐに行けるようにして」：MENUの「★ お気に入り」で一覧が直接開く・初めの並びで「目的地・★」の隣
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
    o=await E("[...document.querySelectorAll('.pg[data-p] button')].map(b=>b.id).filter(Boolean)")
    i=o.index('b-dest') if 'b-dest' in o else -1
    print('OK favNext' if i>=0 and o[i+1]=='b-favl' else 'NG favNext %s'%o[max(0,i-1):i+3])
    r=await E("(()=>{document.getElementById('b-favl').click();const f=document.getElementById('sh-fav'),d=document.getElementById('sh-dest');return[!f.hidden,d?d.hidden:true,document.getElementById('b-favl').textContent]})()")
    print('OK favOpen' if r[0] and r[1] and 'お気に入り' in r[2] else 'NG favOpen %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
