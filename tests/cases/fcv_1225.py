import os,json,asyncio,datetime,re,urllib.parse
# 2026-12-25 総司令「雨と風、結露予報の8・16・24・36時間前の予報がどうだったかをグラフに」「なぜ当たり、なぜ外れたのかレポートを OneDrive に」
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
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    runs=[];puts=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.open-meteo.com/v1/forecast' in u and 'past_days=3' in u:return await r.fulfill(body=json.dumps(om()),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'single-runs-api.open-meteo.com' in u:
        q=urllib.parse.parse_qs(urllib.parse.urlparse(u).query);runs.append(q['run'][0]);return await r.fulfill(body=json.dumps(runj(q['run'][0])),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'graph.microsoft.com' in u and r.request.method=='PUT':puts.append([u,r.request.post_data or ''][0:2]);return await r.fulfill(body='{}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("window.__odTest({tk:async()=>'tok',acct:{username:'qa'}})")
    await E("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(5000)
    g=await E("""(()=>{const c=s=>document.querySelectorAll('#wc-rain path[stroke="'+s+'"]').length,w=s=>document.querySelectorAll('#wc-wind path[stroke="'+s+'"]').length,wb=document.querySelectorAll('#wc-wind rect[fill="#c9f06b"]').length,rb=document.querySelectorAll('#wc-rain rect[fill="#ffd23a"]').length;window.__wb=[wb,rb];
      return{r8:c('#ffffff'),r36:c('#7d8b99'),w24:w('#ffb02e'),strips:document.querySelectorAll('#wc-dew rect.fcvs').length,leg:document.querySelector('#wc-rain').closest('.wc').querySelector('.wlg').textContent,dl:document.querySelector('#wc-dew').closest('.wc').querySelector('.wlg').textContent}})()""")
    print('OK msmFetch' if len(runs)>=10 and all(re.match(r'^\d{4}-\d\d-\d\dT(00|03|06|09|12|15|18|21):00$',x) for x in runs) else 'NG msmFetch %s %s'%(len(runs),runs[:3]))
    g.update(dict(zip(['wb','rb'],await E('window.__wb'))));print('OK leadLines' if g['wb']>=60 and g['rb']>=3 and g['r8']>=1 and g['r36']>=1 and g['w24']>=1 and '8h前' in g['leg'] and '36h前' in g['leg'] else 'NG leadLines %s'%g)
    rv=await E("""(()=>{const R=[...document.querySelectorAll('.wrev .revd')];const b=R[0]&&R[0].querySelector('button');if(b)b.click();return{n:R.length,t:R.map(x=>x.textContent).join(' / ').slice(0,400),sc:document.querySelector('#wc-rain').closest('.wc')?[...document.querySelectorAll('#wxg-grid .scr')].map(s=>Math.round(s.scrollLeft)).slice(0,2):null}})()""")
    print('OK review' if rv['n']>=2 and '☔ 雨' in rv['t'] and '→' in rv['t'] and ('当たった' in rv['t'] or 'まずまず' in rv['t'] or '外れ' in rv['t']) and '結露' in rv['t'] else 'NG review %s'%rv)
    print('OK dewStrips' if g['strips']>50 and '36時間前の結露予報' in g['dl'] else 'NG dewStrips %s'%g)
    day=(now-datetime.timedelta(days=1)).strftime('%Y-%m-%d')
    rp=await E("d=>{const r=__qa.fcvReport(window.__qa.tr?__qa.tr():null,d);return r}",day) if False else None
    md=next((urllib.parse.unquote(x[0]) for x in puts if x[0].endswith('.md:/content') and day in urllib.parse.unquote(x[0])),None)
    body=next((x[1] for x in puts if x[0].endswith('.md:/content') and day in urllib.parse.unquote(x[0])),'')
    js=next((x[1] for x in puts if x[0].endswith('.json:/content') and day in urllib.parse.unquote(x[0])),'')
    print('OK odPath' if md and '/Apps/CockpitNav/wx/verify/'+day[:4]+'/'+day[5:7]+'/'+day+'-' in md else 'NG odPath %s'%[urllib.parse.unquote(x[0]) for x in puts][:4])
    ok=all(k in body for k in ['予報の答え合わせ','## 雨','## 風','## 結露','### なぜ','8時間前','36時間前'])
    print('OK reportMd' if ok else 'NG reportMd %s'%body[:300])
    why=('雲が予報より少なく' in body) and ('強めに予報' in body)
    print('OK reportWhy' if why else 'NG reportWhy %s'%body[-1500:])
    try:J=json.loads(js);jo=J.get('app')=='cockpit-nav-fcv' and J.get('day')==day and 'latitude' not in js and 'la' not in J
    except Exception as e:jo=False
    print('OK reportJson' if jo else 'NG reportJson %s'%js[:200])
    n1=len(puts);await E("__qa.fcvDaily(window.__trForQA||null)");await pg.wait_for_timeout(300)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
