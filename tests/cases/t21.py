import os
import json,asyncio,datetime as dt
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PUTS=[];MET=[]
T0=1795741200  # 2026-11-27 10:00 JST
TRK={"trk":[[T0+i*60,35.70+i*0.001,140.0,30,0,None,None,0] for i in range(30)],"wx":[{"t":(T0+i*600)*1000,"T":12.0,"H":60,"dew":4.5,"ws":2,"P":1015} for i in range(3)]}
PARK={"app":"cockpit-nav-park","ev":[{"id":1,"start":T0+3600,"end":T0+3*3600,"la":35.73,"lo":140.01}]}
def om(u):
  q=parse_qs(urlparse(u).query);MET.append(u.split('?')[0]);la=q['latitude'][0].split(',');n=len(la)
  D=q['start_date'][0];T=[f"{D}T{h:02d}:00" for h in range(24)]
  def one(i):
    hv={k:[10.5+i for _ in T] for k in q['hourly'][0].split(',')};hv['time']=T;hv['is_day']=[1]*24
    if 'archive' in u and D>='2026-11-28':hv={k:[None]*24 for k in hv};hv['time']=T
    return {"latitude":float(la[i])+0.01,"longitude":140.0,"hourly":hv}
  r=[one(i) for i in range(n)];return r if n>1 else r[0]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1000,'height':1400},geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'open-meteo.com' in u and 'start_date' in u:return await r.fulfill(body=json.dumps(om(u)),content_type='application/json')
      if 'amedastable' in u:return await r.fulfill(body=json.dumps({"45401":{"kjName":"船橋","elems":"11111111","lat":[35,42.5],"lon":[140,0.5]}}),content_type='application/json')
      if '/amedas/data/point/45401/20261127_09' in u:return await r.fulfill(body=json.dumps({"20261127100000":{"temp":[11.2,0],"humidity":[58,0],"wind":[2.1,0]},"20261127101000":{"temp":[11.3,0]}}),content_type='application/json')
      if '/amedas/data/point/' in u:return await r.fulfill(status=404,body='')
      if 'graph.microsoft.com' in u:
        path=u.split('root:')[1] if 'root:' in u else u
        if m=='PUT':PUTS.append((path,r.request.post_data));return await r.fulfill(status=500 if os.environ.get('T26') else 201,body='{"eTag":"E"}',content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/2026/11/27:/children'):return await r.fulfill(body=json.dumps({"value":[{"name":"10-dev.json"}]}),content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/2026/11/27/10-dev.json:/content'):return await r.fulfill(body=json.dumps(TRK),content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/park:/children'):return await r.fulfill(body=json.dumps({"value":[{"name":"2026-11-dev.json"}]}),content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/park/2026-11-dev.json:/content'):return await r.fulfill(body=json.dumps(PARK),content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/dew/2026/11:/children'):return await r.fulfill(body=json.dumps({"value":[{"name":"27-dev.json"}]}),content_type='application/json')
        if path.startswith('/Apps/CockpitNav/log/dew/2026/11/27-dev.json:/content'):return await r.fulfill(body=json.dumps({"runs":[{"run":T0+120,"ok":True}]}),content_type='application/json')
        return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(1000)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})")
    await pg.evaluate("document.getElementById('b-log').click();document.getElementById('wx-d').open=true")
    await pg.evaluate("document.getElementById('bf-a').value='2026-11-27';document.getElementById('bf-b').value='2026-11-28';document.getElementById('bf-go').click()")
    for i in range(30):
      await pg.wait_for_timeout(1000)
      if '全' in await pg.evaluate("document.getElementById('bf-st').textContent"):break
    print('ST',await pg.evaluate("document.getElementById('bf-st').textContent"))
    print((await pg.evaluate("document.getElementById('bf-view').innerText"))[:1500])
    for path,body in PUTS:
      if 'backfill' in path:
        j=json.loads(body);r=j['runs'][0];h=[x for x in r['hours'] if x['t']==T0][0]
        print(path.split('/log/')[1][:40],r['counts'],r['src']['ra'],'\n hour10',json.dumps(h,ensure_ascii=False)[:700])
    print('MET',sorted(set(MET)));print('ERR',errs[:3]);await b.close()
asyncio.run(main())
