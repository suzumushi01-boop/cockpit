import os,asyncio,json
# 2026-12-29 総司令「雲の高さがわかるといい」「ほかのおすすめも全部」：雲の高さ・雲底・視界（霧）・0℃の高さ（凍結）・雷のなりやすさ・突風・ルートの天気
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
def om(n):
  import datetime
  t0=datetime.datetime.now().replace(minute=0,second=0,microsecond=0)
  T=[(t0+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(24)]
  return [{'elevation':800 if k==3 else 20,'hourly':{'time':T,'temperature_2m':[0.5 if k==3 else 6]*24,'precipitation':[0]*24,'visibility':[600 if k==1 else 20000]*24,'freezing_level_height':[700]*24,'wind_gusts_10m':[8]*24,'cape':[0]*24,'cloud_cover_low':[10]*24}} for k in range(n)]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.open-meteo.com' in u and 'freezing_level_height' in u and ',' in u.split('latitude=')[1].split('&')[0]:return await r.fulfill(body=json.dumps(om(6)),content_type='application/json',headers={'access-control-allow-origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    a=await E("""(()=>{const n=new Date();n.setMinutes(0,0,0);const T=[];for(let i=0;i<24;i++){const d=new Date(n.getTime()+i*3600e3);T.push(d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+'T'+String(d.getHours()).padStart(2,'0')+':00')}
     const A=v=>Array(24).fill(v),h={time:T,temperature_2m:A(3),dew_point_2m:A(1),cloud_cover_low:A(80),cloud_cover_mid:A(20),cloud_cover_high:A(5),visibility:A(20000),cape:A(0),wind_gusts_10m:A(10),freezing_level_height:A(1500)};h.visibility[3]=400;h.cape[5]=1800;h.wind_gusts_10m[6]=19;h.temperature_2m[8]=0.5;
     __qa.stQ.alt=30;__qa.fcSet({hourly:h,elevation:30});__qa.skyCalc();const s=__qa.skyQ(),x=__qa.skyHtml();const said=[];speechSynthesis.speak=u=>{if(u&&u.text)said.push(u.text)};__qa.pref().amode='voice';__qa.skyWarn();
     return{base:s.base,fog:s.fog&&s.fog[0],thun:!!s.thun,gust:s.gust&&s.gust[0],ice:!!s.ice,html:x.includes('雲の底')&&x.includes('霧')&&x.includes('雷雨'),said}})()""")
    ok=a['base']==250 and a['fog']==400 and a['thun'] and a['gust']==19 and a['ice'] and a['html'] and any('霧' in t for t in a['said'])
    print('OK skyNow' if ok else 'NG skyNow %s'%a)
    r=await E("""(async()=>{const P=[];for(let i=0;i<60;i++)P.push([35.70+i*0.002,139.98]);__qa.guideSet({P,prog:0,nav:{dest:'テスト',dist:13000,dur:1200}});await __qa.rtwFetch();const R=__qa.rtwQ();return{n:R&&R.pts.length,w:R&&R.pts.map(x=>(x.warn||[]).join('')),h:__qa.rtwHtml().includes('ルートの天気')}})()""")
    print('OK routeWx' if r['n']==6 and '霧' in r['w'][1] and '凍結' in r['w'][3] and r['w'][0]=='' and r['h'] else 'NG routeWx %s'%r)
    await E("__qa.guideSet(null)")
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
