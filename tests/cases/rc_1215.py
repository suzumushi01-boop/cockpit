import os,asyncio
# 2026-12-15 総司令「ライバルの機能を取り込む」：ルート条件（有料・高速・フェリーを使わない、距離優先）、話す前の合図、目的地の方向線
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    seen=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'router.project-osrm.org' in u:
        seen.append(u)
        R=lambda d:{"distance":d,"duration":d/10,"geometry":{"coordinates":[[139.70,35.68],[139.71,35.69]]},"legs":[{"steps":[],"distance":d,"duration":d/10}]}
        return await r.fulfill(body='{"code":"Ok","routes":[%s]}'%','.join(__import__('json').dumps(R(d)) for d in (5000,3000,4000)),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    a=await pg.evaluate("__qa.rcEx()+'|'+__qa.rcTT()")
    await pg.evaluate("document.getElementById('b-set').click()");await pg.wait_for_timeout(200)
    await pg.evaluate("document.querySelector('#set-rooms [data-room=nav]').click()")
    vis=await pg.evaluate("[...document.querySelectorAll('#sh-set .sblk')].filter(b=>!b.hidden).map(b=>(b.querySelector('h3')||{}).textContent).join('|')")
    for k in ['rcToll','rcFerry','rcShort']:await pg.click(f'[data-rc={k}]')
    c=await pg.evaluate("__qa.rcEx()+'|'+__qa.rcTT()")
    print('OK rcParam' if a=='|' and 'exclude=toll,ferry' in c and 'avoid=tollRoads' in c and 'avoid=ferries' in c and 'routeType=shortest' in c and 'ルート条件' in vis else 'NG rcParam %r %r %r'%(a,c,vis))
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.68,longitude:139.70,accuracy:5,altitude:5,speed:0,heading:0}})")
    r=await pg.evaluate("__qa.osrmT([[35.68,139.70],[35.69,139.71]]).then(r=>r.distance)")
    print('OK rcOsrm' if r==3000 and seen and 'exclude=toll,ferry' in seen[-1] and 'alternatives=3' in seen[-1] else 'NG rcOsrm %s %s'%(r,seen[-1:]))
    n0=await pg.evaluate("__qa.dLineTry({lat:35.70,lon:139.75})")
    await pg.click('[data-rc=dLine]')
    n1=await pg.evaluate("__qa.dLineTry({lat:35.70,lon:139.75})")
    print('OK dLine' if n0==0 and n1>=2 else 'NG dLine %s %s'%(n0,n1))
    await pg.evaluate("document.querySelector('#set-rooms [data-room=snd]').click()")
    await pg.click('#pre-chime');await pg.evaluate("window.__vLog=[]")
    await pg.set_viewport_size({'width':844,'height':390});await pg.wait_for_timeout(300)
    v=await pg.evaluate("new Promise(res=>{window.__vLog=[];__qa.sayT('テスト');setTimeout(()=>res(__vLog.join(',')),700)})")
    print('OK preChime' if v.startswith('pre') and 'ja:テスト' in v else 'NG preChime %r'%v)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
