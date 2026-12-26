import os,asyncio,json
# 2026-12-26 総司令「起点と終点の住所は、この一覧に表示して」「0キロのものは全て一括で表示非表示」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    rv=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'LonLatToAddress' in u:
        rv.append(u);nm='飯山満町二丁目' if 'lat=35.7000' in u else '米ケ崎町'
        return await r.fulfill(body=json.dumps({'results':{'muniCd':'12204','lv01Nm':nm}}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("""(()=>{const n=Date.now();__qa.setTrips([{id:1,start:n-7200e3,end:n-6600e3,dist:3100,pts:[[35.7000,139.98],[35.7050,139.985],[35.7100,139.99]]},{id:2,start:n-3600e3,end:n-3600e3,dist:0,pts:[[35.7,139.98]]},{id:3,start:n-1800e3,end:n-1700e3,dist:20,pts:[[35.7,139.98]]}]);document.getElementById('b-hist').click()})()""")
    await pg.wait_for_timeout(2500)
    r=await E("""(()=>({n:document.querySelectorAll('#hlist .trip').length,z:document.getElementById('h-zero').textContent,ad:[...document.querySelectorAll('#hlist .ad')].map(x=>x.textContent)}))()""")
    print('OK zeroHidden' if r['n']==1 and '2件' in r['z'] else 'NG zeroHidden %s'%r)
    print('OK listAddr' if r['ad']==['S飯山満町二丁目','G米ケ崎町'] and len(rv)==2 else 'NG listAddr %s %s'%(r,len(rv)))
    await E("document.getElementById('h-zero').click()");n2=await E("document.querySelectorAll('#hlist .trip').length")
    await E("document.getElementById('h-zero').click()");n3=await E("document.querySelectorAll('#hlist .trip').length")
    print('OK zeroToggle' if n2==3 and n3==1 else 'NG zeroToggle %s %s'%(n2,n3))
    await E("__qa.hList()");await pg.wait_for_timeout(800)
    print('OK addrCached' if len(rv)==2 else 'NG addrCached %s'%len(rv))
    w=await E("(()=>{const t=document.querySelector('#hlist .trip .t');return t.getBoundingClientRect().width})()")
    print('OK wideText' if w>250 else 'NG wideText %s'%w)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
