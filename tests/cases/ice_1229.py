import os,asyncio,json
# 2026-12-29 総司令「凍結予報は切実に欲しい。結露と一緒に見たい」：気温・結露カードに路面凍結の帯（地面0cm→無ければボディ推定 0℃以下＋濡れ＝凍結、1℃以下＝おそれ）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.open-meteo.com/v1/forecast' in u and 'past_days=3' in u:
        import datetime
        t0=datetime.datetime.utcnow()+datetime.timedelta(hours=9);t0=t0.replace(minute=0,second=0,microsecond=0)-datetime.timedelta(hours=72)
        T=[(t0+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(144)];A=lambda v:[v]*144
        h={'time':T,'temperature_2m':A(4),'dew_point_2m':A(1),'relative_humidity_2m':A(80),'precipitation_probability':A(10),'precipitation':A(0),'wind_speed_10m':A(2),'wind_direction_10m':A(270),'wind_gusts_10m':A(4),'cloud_cover':A(30),'is_day':A(0),'visibility':A(20000),'pressure_msl':A(1015),'shortwave_radiation':A(0),'apparent_temperature':A(2),'uv_index':A(0),'cape':A(0),'soil_temperature_0cm':A(5)}
        for k in range(74,78):h['soil_temperature_0cm'][k]=-1;h['relative_humidity_2m'][k]=95
        for k in range(78,80):h['soil_temperature_0cm'][k]=0.5
        return await r.fulfill(body=json.dumps({'latitude':35.7,'longitude':139.9,'hourly':h}),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(2500)
    g=await E("""(()=>{const c=document.querySelector('#wc-dew').closest('.wc');return{hi:document.querySelectorAll('#wc-dew rect.icez[fill="#9fdcff"]').length,lo:document.querySelectorAll('#wc-dew rect.icez[fill="#3d7fb0"]').length,hd:c.querySelector('.hd').textContent,lg:c.querySelector('.wlg').textContent}})()""")
    print('OK iceBand' if g['hi']>=3 and g['lo']>=1 and '凍結' in g['hd'] and '警戒' in g['hd'] and '❄ 凍結' in g['lg'] and '路面凍結' in g['lg'] else 'NG iceBand %s'%g)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
