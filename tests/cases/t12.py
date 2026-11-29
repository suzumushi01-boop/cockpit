import os
import json,asyncio,re
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PUTS={};GEO={'n':0,'g':0}
T0=1795827600  # 2026-11-28 10:00 JST
TRK={"app":"cockpit-nav-log","ver":2,"trk":[[T0+i*60,35.70+i*0.003,140.0,40,0,None,None,0] for i in range(20)],"wx":[]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1200,'height':760},geolocation={'latitude':35.70,'longitude':139.98},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if 'nominatim' in u and '/search' in u:
        GEO['n']+=1
        if 'Pasar' in u: return await r.fulfill(body=json.dumps([{"lat":"34.0","lon":"135.0"}]),content_type='application/json')  # 遠すぎ→不採用
        return await r.fulfill(body=json.dumps([{"lat":"35.70%02d"%GEO['n'],"lon":"140.02"}]),content_type='application/json')
      if 'AddressSearch' in u:GEO['g']+=1;return await r.fulfill(body='[]',content_type='application/json')
      if 'graph.microsoft.com' in u:
        if m=='PUT':PUTS[u.split('root:')[1]]=r.request.post_data;return await r.fulfill(status=201,body='{}')
        if '/log/2026/11/28:/children' in u:return await r.fulfill(body=json.dumps({"value":[{"name":"10-dev.json","size":10}]}),content_type='application/json')
        if '10-dev.json:/content' in u:return await r.fulfill(body=json.dumps(TRK),content_type='application/json')
        if '/log/2026/11:/children' in u:return await r.fulfill(body=json.dumps({"value":[{"name":"28"}]}),content_type='application/json')
        return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2500)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})")
    await pg.evaluate("document.getElementById('b-log').click()");await pg.wait_for_timeout(800)
    await pg.set_input_files('#hd-file',os.path.join(os.environ['QA_DIR'],'fixtures','honda-total-care.json'))
    await pg.wait_for_timeout(1500);print('ST1',await pg.evaluate("document.getElementById('hd-st').textContent"))
    for i in range(90):
      await pg.wait_for_timeout(1000);t=await pg.evaluate("document.getElementById('hd-st').textContent")
      if '地図に出せる' in t:break
    print('ST2',t,'geo calls',GEO)
    j=json.loads(PUTS.get('/Apps/CockpitNav/log/honda/honda.json:/content','{}'));print('PUT honda',len(j.get('eco',{})),len(j.get('stops',[])),sum('la' in s for s in j.get('stops',[])),[s['name'] for s in j['stops'] if s.get('geo')=='none'][:8])
    await pg.fill('#lg-d','2026-11-28');await pg.evaluate("document.getElementById('lg-d').dispatchEvent(new Event('change'))");await pg.evaluate("document.getElementById('lg-load').click()");await pg.wait_for_timeout(1500)
    print('HD',(await pg.inner_text('#lg-hd'))[:500])
    print('CAL hd',await pg.evaluate("[...document.querySelectorAll('#lg-cal button.hd')].map(b=>b.textContent).join(',')"))
    await pg.screenshot(path=os.environ.get('QA_OUT','/tmp')+'/h1.png',full_page=False)
    await pg.evaluate("document.getElementById('hd-pin').click()");await pg.wait_for_timeout(800)
    print('chip',await pg.is_visible('#hdchip'))
    await pg.screenshot(path=os.environ.get('QA_OUT','/tmp')+'/h2.png')
    await pg.evaluate("document.getElementById('hdchip').click()");print('chip after',await pg.is_visible('#hdchip'))
    await pg.evaluate("document.getElementById('b-log').click()");await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('[data-lgt=q]').click()");await pg.wait_for_timeout(1000)
    print('Q',(await pg.inner_text('#lg-qv'))[-400:])
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
