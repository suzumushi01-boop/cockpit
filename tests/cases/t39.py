import os,json,asyncio,datetime
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
def om(soft=False):
  now=datetime.datetime.utcnow()+datetime.timedelta(hours=9);b=now.replace(minute=0,second=0,microsecond=0)-datetime.timedelta(hours=72)
  T=[(b+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(144)];n=len(T)
  # 予報の72〜80時間目：突風12（注意）→風11・突風16（警戒）、湿度95（警戒）
  W=[11 if 76<=i<80 else 2 for i in range(n)];G=[16 if 76<=i<80 else 12 if 73<=i<76 else 4 for i in range(n)];RH=[95 if 74<=i<78 else 85 if 78<=i<82 else 50 for i in range(n)]
  if soft:W=[6 if 76<=i<80 else 2 for i in range(n)];G=[8 if 76<=i<80 else 3 for i in range(n)];RH=[50]*n
  h={'time':T,'temperature_2m':[10]*n,'dew_point_2m':[0]*n,'relative_humidity_2m':RH,'precipitation_probability':[0]*n,'precipitation':[0]*n,'wind_speed_10m':W,'wind_direction_10m':[0]*n,'wind_gusts_10m':G,'cloud_cover':[50]*n,'is_day':[1]*n,'visibility':[20000]*n,'pressure_msl':[1015]*n,'shortwave_radiation':[0]*n}
  return {'latitude':35.7,'longitude':140.0,'hourly':h}
async def main():
  async with async_playwright() as p:
   for soft in (False,True):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.open-meteo.com/v1/forecast' in u and 'past_days=3' in u:return await r.fulfill(body=json.dumps(om(soft)),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(2500)
    r=await pg.evaluate("Object.fromEntries(['wc-dew','wc-hum','wc-rain','wc-wind','wc-pres'].map(id=>{const e=document.getElementById(id);return[id,e?[e.querySelectorAll('path.lv1').length,e.querySelectorAll('path.lv2').length]:null]}))")
    print(r)
    if soft:
      lv=await pg.evaluate("document.querySelector('#wc-wind').closest('.wc').querySelector('.lv').textContent")
      print('OK strictWind' if r['wc-wind'][0]>=1 and r['wc-wind'][1]==0 and lv=='注意' else 'NG strictWind',lv)
    else:
      print('OK rainColored' if r['wc-wind'] and r['wc-wind'][0]>0 and r['wc-wind'][1]>0 else 'NG rain')   # 12/25 雨と風を分けた：強い風・突風の色は「風」のカード
      print('OK humColored' if r['wc-hum'] and r['wc-hum'][0]>0 and r['wc-hum'][1]>0 else 'NG hum')
      print('OK calmPlain' if r['wc-pres']==[0,0] else 'NG pres')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
