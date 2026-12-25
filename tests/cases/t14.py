import os
import json,asyncio,datetime as dt,re
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 回帰：朝の取得は5時から。0〜5時台に流すと結果が変わるので、その時間帯はアプリと模擬の時計を同じだけ進めて10時台として判定させる（アプリ本体に検査用の窓口を足さない）
PUTS=[];GETS=[];CNT={'om':0,'warn':0}
J=lambda o:json.dumps(o)
# 時刻に左右されないように：日本時間の0〜5時台に動かしたときは、アプリと模擬の両方の時計を同じだけ進めて10時台にする（朝の取得は5時以降のため）
_h=(dt.datetime.utcnow()+dt.timedelta(hours=9)).hour;OFF=dt.timedelta(hours=(10-_h) if _h<6 else 0)
JNOW=lambda:dt.datetime.utcnow()+dt.timedelta(hours=9)+OFF
CLOCK="(()=>{const O=%d,D=Date;class F extends D{constructor(...a){if(a.length)super(...a);else super(D.now()+O)}static now(){return D.now()+O}};window.Date=F})()"%int(OFF.total_seconds()*1000)
def om(u):
  q=parse_qs(urlparse(u).query);model=q.get('models',['-'])[0]
  now=JNOW();base=now.replace(minute=0,second=0,microsecond=0)
  if 'past_days' in q:  # WX TREND
    T=[(base-dt.timedelta(hours=72)+dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(144)]
  else:
    T=[(base-dt.timedelta(hours=24)+dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(96)]
  n=len(T);hv={k:[5.0+(i%7) for i in range(n)] for k in q.get('hourly',['temperature_2m'])[0].split(',')}
  hv['time']=T
  if model=='jma_seamless':hv['wind_gusts_10m']=[None]*n;hv['visibility']=[None]*n
  hv['is_day']=[1]*n
  D=[(base+dt.timedelta(days=i)).strftime('%Y-%m-%d') for i in range(16)]
  dv={}
  if 'daily' in q:
    for k in q['daily'][0].split(','):
      dv[k]=[(d+'T06:20' if k in('sunrise','sunset') else 3.0) for d in D]
    if model=='jma_seamless':
      for k in dv:dv[k]=dv[k][:11]+[None]*5
      CNT['jd']=CNT.get('jd',0)+1
      if CNT['jd']==1:dv={}
    dv['time']=D
  CNT['om']+=1
  return {"latitude":35.7125,"longitude":140.0125,"hourly":hv,**({"daily":dv} if dv else {})}
AREA={"class20s":{"1220400":{"name":"船橋市","parent":"122041"}},"class15s":{"122041":{"parent":"120010"}},"class10s":{"120010":{"parent":"120000"}}}
def warn():
  CNT['warn']+=1
  w=[{"code":"14","status":"発表"},{"code":"15","status":"継続"}] if CNT['warn']==1 else [{"code":"15","status":"継続"},{"code":"14","status":"解除"}]
  return {"reportDatetime":"2026-11-29T10:00:00+09:00","areaTypes":[{},{"areas":[{"code":"1220400","warnings":w}]}]}
REMOTE_ID='zz:home:best_match:1:remote';DEV=['?']
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(timezone_id='Asia/Tokyo',viewport={'width':1200,'height':760},geolocation={'latitude':35.7012,'longitude':140.0034},permissions=['geolocation'])
    pg=await ctx.new_page();await pg.add_init_script(CLOCK);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    today=JNOW().strftime('%Y/%m/%d')
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if 'api.open-meteo.com/v1/forecast' in u:return await r.fulfill(body=J(om(u)),content_type='application/json')
      if 'LonLatToAddress' in u:GETS.append(u);return await r.fulfill(body=J({"results":{"muniCd":"12204"}}),content_type='application/json')
      if 'area.json' in u:return await r.fulfill(body=J(AREA),content_type='application/json')
      if '/warning/data/warning/120000.json' in u:return await r.fulfill(body=J(warn()),content_type='application/json')
      if 'amedastable' in u:return await r.fulfill(body=J({"45401":{"kjName":"船橋","lat":[35,42.5],"lon":[140,0.5]}}),content_type='application/json')
      if 'latest_time.txt' in u:return await r.fulfill(body='2026-11-29T10:30:00+09:00',content_type='text/plain')
      if 'amedas/data/map/' in u:return await r.fulfill(body=J({"45401":{"temp":[11.0,0],"humidity":[42,0],"wind":[5.2,0],"windDirection":[14,0],"precipitation1h":[0.0,0],"sun1h":[1.0,0]}}),content_type='application/json')
      if 'graph.microsoft.com' in u:
        path=u.split('root:')[1] if 'root:' in u else u
        if m=='PUT':
          hd=r.request.headers;PUTS.append((path,hd.get('if-match'),r.request.post_data))
          if f'/wx/fcst/{today}-' in path:
            CNT['fput']=CNT.get('fput',0)+1
            if CNT['fput']==1:return await r.fulfill(status=412,body='{}')   # ほかの端末が先に書いた想定
          return await r.fulfill(status=201,body=J({"eTag":'"E2"'}),content_type='application/json')
        if f'/wx/obs/{today}-' in path:
          if path.endswith(':/content'):return await r.fulfill(body=J({"app":"cockpit-nav-wx","ver":1,"dev":"OTHER","day":today.replace('/','-'),"runs":[]}),content_type='application/json')
          return await r.fulfill(body=J({"eTag":'"O1"'}),content_type='application/json')
        if f'/wx/fcst/{today}-' in path:
          if path.endswith(':/content'):CNT['fget']=CNT.get('fget',0)+1;return await r.fulfill(body=J({"app":"cockpit-nav-wx","ver":1,"dev":DEV[0],"day":today.replace('/','-'),"runs":[{"id":REMOTE_ID,"run":1,"ok":True,"place":"home","model":"best_match","rows":{"t":[1]}}],"am":{"ok":None,"fail":[{"t":5,"why":"offline"}]}}),content_type='application/json')
          return await r.fulfill(body=J({"eTag":'"E1"'}),content_type='application/json')
        return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2500)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");DEV[0]=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')||localStorage.getItem('pref')||'{}').devId||''")
    await pg.evaluate("document.getElementById('b-log').click()");await pg.wait_for_timeout(500)
    await pg.evaluate("const c=document.getElementById('lg-on');if(!c.checked)c.click()")
    await pg.evaluate("document.getElementById('wx-home').click();document.getElementById('wx-home').click()");await pg.wait_for_timeout(6000)
    await pg.evaluate("document.getElementById('b-wxg')&&document.getElementById('b-wxg').click()");await pg.wait_for_timeout(1500)  # WX TREND → dew + trend run
    await pg.evaluate("document.getElementById('wx-now').click()");await pg.wait_for_timeout(9000)
    print('OM calls',CNT,'gsi lat/lon',[re.findall(r'lat=([\d.]+)&lon=([\d.]+)',g) for g in GETS][:2])
    print('ST',await pg.evaluate("document.getElementById('wx-st').textContent"))
    for path,im,body in PUTS:
      try:j=json.loads(body) if body else {}
      except Exception:j={}   # 12/25：予報の答え合わせのレポート（.md）も OneDrive に書くので、JSON でないものは飛ばす
      info={k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in j.items() if k in('kind','runs','am','ev','chk','day','month','rows')}
      print('PUT',(path.split('/log/')+[path])[1][:60],'If-Match',im,info)
    fc=[json.loads(b) for p,i,b in PUTS if '/wx/fcst/' in p][-1]
    print('fcst ids',[ (r['id'].split(':',1)[1],r.get('same','').split(':',1)[-1] if r.get('same') else '', r.get('ok'), r.get('place'), r.get('gkm'), r.get('near')) for r in fc['runs']][:12])
    print('am',fc.get('am'))
    r0=[r for r in fc['runs'] if r.get('rows') and r['model']=='jma_seamless']
    if r0:print('jma missing',r0[0]['missing'],'got',r0[0]['got'],'lead0',r0[0]['rows']['lead'][:2],'la/lo',r0[0]['la'],r0[0]['lo'],r0[0].get('gla'))
    dl=[json.loads(b) for p,i,b in PUTS if '/wx/daily/' in p]
    if dl:print('daily',[(r['model'],r.get('got'),r.get('missing')) for r in dl[-1]['runs']][:4])
    wn=[json.loads(b) for p,i,b in PUTS if '/wx/warn/' in p]
    if wn:print('warn ev',[(e['ev'],e['code'],e['st'],e['place']) for e in wn[-1]['ev']],'chk',wn[-1]['chk'])
    ob=[json.loads(b) for p,i,b in PUTS if '/wx/obs/' in p]
    if ob:print('obs am',ob[-1].get('am'))
    dw=[json.loads(b) for p,i,b in PUTS if '/dew/' in p]
    if dw:print('dew wx',[r.get('wx') for r in dw[-1]['runs']])
    print('stwarn',await pg.evaluate("document.getElementById('stwarn').hidden"),await pg.evaluate("document.getElementById('stwarn').textContent"));print('ERR',errs[:3]);await b.close()
asyncio.run(main())
