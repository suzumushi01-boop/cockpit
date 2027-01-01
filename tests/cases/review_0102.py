import os,json,asyncio,datetime,re,urllib.parse
# 2027-01-02 総司令「日別の振り返りが同じコメントばかり。その日何がどうだったか・なぜ・予報はどうだったか・なぜ当たり外れたかを雨・風・気温・結露ほかで。OneDriveに保存」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
now=datetime.datetime.utcnow()+datetime.timedelta(hours=9);B=now.replace(minute=0,second=0,microsecond=0)-datetime.timedelta(hours=72)
def om():
  T=[(B+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(144)];n=len(T)
  # 実績：44〜49時間目に雨（2mm）、夜は晴れて結露
  PR=[2.0 if 44<=i<50 else 0 for i in range(n)]
  h={'time':T,'temperature_2m':[6]*n,'dew_point_2m':[4]*n,'relative_humidity_2m':[90]*n,'precipitation_probability':[0]*n,'precipitation':PR,'wind_speed_10m':[2]*n,'wind_direction_10m':[0]*n,'wind_gusts_10m':[5]*n,'cloud_cover':[10]*n,'is_day':[0 if (int(t[11:13])<6 or int(t[11:13])>=18) else 1 for t in T],'visibility':[20000]*n,'pressure_msl':[1015]*n,'shortwave_radiation':[0]*n}
  return {'latitude':35.7,'longitude':140.0,'hourly':h}
def runj(run):
  r=datetime.datetime.strptime(run,'%Y-%m-%dT%H:%M')+datetime.timedelta(hours=9)
  T=[(r+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(60)];n=len(T)
  # MSM の過去の回：雨を2時間遅く・少なめに、雲は多め（結露を見逃す）、風は強め
  PR=[]
  for t in T:
    k=int((datetime.datetime.strptime(t,'%Y-%m-%dT%H:00')-B).total_seconds()//3600);PR.append(1.0 if 46<=k<52 else 0)
  return {'hourly':{'time':T,'temperature_2m':[6]*n,'dew_point_2m':[2]*n,'relative_humidity_2m':[80]*n,'precipitation':PR,'wind_speed_10m':[4]*n,'wind_gusts_10m':[9]*n,'cloud_cover':[90]*n,'shortwave_radiation':[0]*n,'is_day':[0]*n}}
def prev():
  T=[(B+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(144)];n=len(T);h={'time':T}
  for d in (1,2):
    h['precipitation_previous_day%d'%d]=[1.0 if 46<=i<52 else 0 for i in range(n)];h['temperature_2m_previous_day%d'%d]=[6]*n;h['dew_point_2m_previous_day%d'%d]=[2]*n;h['relative_humidity_2m_previous_day%d'%d]=[80]*n
    h['wind_speed_10m_previous_day%d'%d]=[4]*n;h['wind_gusts_10m_previous_day%d'%d]=[9]*n;h['cloud_cover_previous_day%d'%d]=[90]*n;h['shortwave_radiation_previous_day%d'%d]=[0]*n
  return {'hourly':h}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    puts=[];pv=[]
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'previous-runs-api.open-meteo.com' in u:pv.append(u);return await r.fulfill(body=json.dumps(prev()),content_type='application/json',headers=h)
      if 'api.open-meteo.com/v1/forecast' in u and 'past_days=3' in u:return await r.fulfill(body=json.dumps(om()),content_type='application/json',headers=h)
      if 'single-runs-api.open-meteo.com' in u:return await r.fulfill(status=500,body='{}',content_type='application/json',headers=h)
      if 'graph.microsoft.com' in u and r.request.method=='PUT':puts.append([urllib.parse.unquote(u),r.request.post_data or '']);return await r.fulfill(body='{}',content_type='application/json',headers=h)
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("window.__odTest({tk:async()=>'tok',acct:{username:'qa'}})")
    await E("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(6000)
    t=await E("(()=>[...document.querySelectorAll('.wrev .revd')].map(x=>x.textContent).join(' / ')) ()")
    print('OK prevRuns' if pv and '_previous_day1' in pv[0] and '前の回の予報' in t else 'NG prevRuns %s %s'%(len(pv),t[:300]))
    ok=all(k in t for k in ['その日：','どうして：','予報は：','洗車メモ：','℃','結露'])
    print('OK story' if ok and '同じ' not in t[:5] else 'NG story %s'%t[:600])
    print('OK why' if '放射冷却' in t and ('泥はね' in t) else 'NG why %s'%t[:800])
    rv=[x for x in puts if '/Apps/CockpitNav/wx/review/' in x[0]]
    md=next((x[1] for x in rv if x[0].endswith('.md:/content')),'');js=next((x[1] for x in rv if x[0].endswith('.json:/content')),'')
    try:J=json.loads(js);jo=J.get('app')=='cockpit-nav-review' and 'act' in J and 'wash' in J and 'latitude' not in js and '"la"' not in js
    except Exception as e:jo=False
    print('OK odReview' if rv and '日別の振り返り' in md and 'どうして' in md and jo else 'NG odReview %s %s'%([x[0] for x in puts][:4],js[:200]))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
