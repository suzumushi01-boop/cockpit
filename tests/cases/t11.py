import os
import json,asyncio,time,datetime as dt
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PUTS={}
def trend(change=0):
  now=dt.datetime.utcnow()+dt.timedelta(hours=9);base=now.replace(minute=0,second=0,microsecond=0)-dt.timedelta(hours=72)
  T=[(base+dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(144)]
  n=len(T);f=lambda v:[v]*n
  return {"hourly":{"time":T,"temperature_2m":f(8+change),"dew_point_2m":f(7),"relative_humidity_2m":f(90),"precipitation_probability":f(0),"precipitation":f(0),"wind_speed_10m":f(1),"wind_gusts_10m":f(2),"cloud_cover":[10]*(n-60)+[None]*60,"is_day":[0]*n,"visibility":f(20000),"pressure_msl":f(1010),"shortwave_radiation":[None]*n}}
CH={'v':0}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1200,'height':700},geolocation={'latitude':35.70,'longitude':139.98},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if 'api.open-meteo.com' in u and 'past_days=3' in u:return await r.fulfill(body=json.dumps(trend(CH['v'])),content_type='application/json')
      if 'graph.microsoft.com' in u:
        if m=='PUT':PUTS[u.split('root:')[1]]=r.request.post_data;return await r.fulfill(status=201,body='{}')
        return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(3000)
    await pg.evaluate("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(500)   # グラフで fetchTrend
    await pg.evaluate("document.getElementById('wxg-up').click()");await pg.wait_for_timeout(800)  # 同じ入力でもう一度
    CH['v']=1
    await pg.evaluate("document.getElementById('wxg-up').click()");await pg.wait_for_timeout(800)  # 入力が変わった
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})")
    await pg.wait_for_timeout(21000)
    for k,v in PUTS.items():
      if '/dew/' in k:
        j=json.loads(v);print(k);print('runs',[(r['ok'],r.get('saved')) for r in j['runs']]);print('rows',len(j['rows']));print(j['rows'][0]);print([ (r['lead'],r['risk'],r['missing']) for r in j['rows'][:6]]);print(j['runs'][1])
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
