import os,json,asyncio,hashlib,datetime as dt
from urllib.parse import urlparse,unquote,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 第043号：Photo Bridge の搬送先での独立照合（SHA-256・バイト数・名前・欠落・余分・重複・件数の矛盾）と撮影文脈（PhotoCtx）。写真・場所・記録はすべて架空
ROOT='洗車ラボデータ/Test';F1='VEZEL_PhotoBridge_11111111-2222-3333-4444-555555555555';F2='VEZEL_PhotoBridge_AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE'
JST=dt.timezone(dt.timedelta(hours=9));T0=int(dt.datetime(2026,11,28,18,41,0,tzinfo=JST).timestamp())
A=b'\xff\xd8photoA'*500;B=b'\xff\xd8photoB'*400;C=b'\xff\xd8photoC'*300
sha=lambda b:hashlib.sha256(b).hexdigest()
def ent(n,b,cd):return {'storedName':n,'sha256':sha(b),'bytes':len(b),**({'creationDate':cd} if cd else {})}
FS={F1:{'a.jpg':A,'a2.jpg':A,'b.jpg':B,'c.jpg':C},F2:{'a.jpg':A,'b.jpg':B+b'x','c.jpg':b'tampered'+C[8:],'extra.jpg':b'zz'}}
MF={F1:{'schema':'VEZEL-PhotoBridge-export-v1','createdAt':'2026-11-30T00:40:00+09:00','receiptCount':4,'uniqueOriginals':3,'entries':[ent('a.jpg',A,'2026-11-28T18:41:00+09:00'),ent('a2.jpg',A,'2026-11-28T18:43:30+09:00'),ent('b.jpg',B,'2026-11-28T18:44:00+09:00'),ent('c.jpg',C,None)]},
    F2:{'schema':'VEZEL-PhotoBridge-export-v1','createdAt':'x','receiptCount':6,'uniqueOriginals':9,'entries':[ent('a.jpg',A,None),ent('b.jpg',B,None),ent('c.jpg',C,None),ent('gone.jpg',A,None),ent('../x.jpg',A,None),ent('a.jpg',A,None)]}}
TRK=[[T0-2400+60*i,35.7000,139.9000+0.0006*i,30,0,10,8,0] for i in range(39)]   # 東へ走る（記録の方位は北＝0）
PARK={'app':'cockpit-nav-park','ver':1,'ev':[{'id':(T0-60)*1000,'start':T0-60,'end':None,'la':35.7,'lo':139.9228,'acc':8,'how':'button'}]}
PUT=[];GET=[]
def om(u):
  q=parse_qs(urlparse(u).query);d0=dt.date.fromisoformat(q['start_date'][0]);d1=dt.date.fromisoformat(q['end_date'][0]);T=[];t=dt.datetime(d0.year,d0.month,d0.day)
  while t.date()<=d1:T.append(t.strftime('%Y-%m-%dT%H:00'));t+=dt.timedelta(hours=1)
  P=[1.0 if x in('2026-11-28T15:00','2026-11-28T16:00') else 0.0 for x in T]
  return {'hourly':{'time':T,'precipitation':P,'temperature_2m':[8]*len(T),'relative_humidity_2m':[80]*len(T),'wind_speed_10m':[3]*len(T),'wind_direction_10m':[90]*len(T),'wind_gusts_10m':[6]*len(T)}}
async def graph(r):
  u=r.request.url;m=r.request.method;pth=unquote(urlparse(u).path.split('root:',1)[1]);q=urlparse(u).query
  J=lambda o,s=200:r.fulfill(status=s,body=json.dumps(o),content_type='application/json')
  if m=='PUT':
    PUT.append((pth,r.request.post_data))
    if pth.startswith('/Apps/CockpitNav/research/ctx/') and sum(1 for p,_ in PUT if p==pth)>1:return await J({},409)
    return await J({'eTag':'e'},201)
  GET.append(pth)
  if pth.endswith(':/children'):
    d=pth[:-len(':/children')]
    if d=='/'+ROOT:return await J({'value':[{'name':F1,'folder':{}},{'name':F2,'folder':{}},{'name':'other','folder':{}}]})
    for f in FS:
      if d=='/'+ROOT+'/'+f:return await J({'value':[{'name':n,'size':len(b),'file':{}} for n,b in FS[f].items()]+[{'name':'manifest.json','size':10,'file':{}}]})
    if d=='/Apps/CockpitNav/log/2026/11/28':return await J({'value':[{'name':'18-ab12.json'}]})
    if d=='/Apps/CockpitNav/log/park':return await J({'value':[{'name':'2026-11-ab12.json'}]})
    return await J({},404)
  if pth.endswith(':/content'):
    f=pth[:-len(':/content')]
    for k in FS:
      if f=='/'+ROOT+'/'+k+'/manifest.json':return await J(MF[k])
      for n,b in FS[k].items():
        if f=='/'+ROOT+'/'+k+'/'+n:return await r.fulfill(status=200,body=b,content_type='image/jpeg')
    if f=='/Apps/CockpitNav/log/2026/11/28/18-ab12.json':return await J({'app':'cockpit-nav-log','ver':2,'trk':TRK,'wx':[{'t':T0-300,'T':8.1,'src':'snap'}]})
    if f=='/Apps/CockpitNav/log/park/2026-11-ab12.json':return await J(PARK)
  return await J({},404)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u and 'cockpit-nav.json' not in u:return await graph(r)
      if 'api.open-meteo.com' in u and 'start_date' in u:return await r.fulfill(body=json.dumps(om(u)),content_type='application/json')
      if 'overpass-api.de' in u:
        d=unquote(u)
        if 'amenity=parking' in d:return await r.fulfill(body=json.dumps({'elements':[{'type':'way','tags':{'amenity':'parking','surface':'gravel'}}]}),content_type='application/json')
        return await r.fulfill(body=json.dumps({'elements':[{'type':'way','tags':{'highway':'track','surface':'gravel'},'geometry':[{'lat':35.7,'lon':139.915},{'lat':35.7,'lon':139.923}]}]}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(300)
    await pg.evaluate("document.getElementById('stwarn').hidden=true")
    r=await pg.evaluate("__qa.pbRun('%s')"%F1);st={i['key']:i['result'] for i in r['items']}
    print('OK verifyClean' if all(v=='PASS' for v in st.values()) and len(st)>=9 else 'NG verifyClean %s'%st)
    qa=[(p_,d) for p_,d in PUT if p_.startswith('/Apps/CockpitNav/qa/photo/')];cx=[(p_,json.loads(d)) for p_,d in PUT if p_.startswith('/Apps/CockpitNav/research/ctx/')]
    print('OK qaSaved' if len(qa)==1 and json.loads(qa[0][1])['kind']=='photo' and json.loads(qa[0][1])['app']=='cockpit-nav-qa' else 'NG qaSaved')
    print('OK onlyNewAreas' if all(p_.startswith(('/Apps/CockpitNav/qa/','/Apps/CockpitNav/research/ctx/')) for p_,_ in PUT) else 'NG onlyNewAreas %s'%[p_ for p_,_ in PUT])
    print('OK noPosInQa' if '35.70' not in qa[0][1] and '139.9' not in qa[0][1] else 'NG noPosInQa')
    sa=sha(A);recA=[c for p_,c in cx if c['photo']['sha256']==sa]
    print('OK sameShaRecords' if len(recA)==2 and {c['photo']['record'] for c in recA}=={1,2} and all(c['photo']['sameShaRecords']==2 for c in recA) else 'NG sameShaRecords %d'%len(recA))
    nt=[(p_,c) for p_,c in cx if c['photo']['sha256']==sha(C)]
    print('OK noTime' if len(nt)==1 and '/ctx/notime/' in nt[0][0] and nt[0][1]['time']['status']=='判定不能' else 'NG noTime')
    c=[c for p_,c in cx if c['photo']['storedName']=='a.jpg'][0];R=c['route'] or {};h=R.get('heading',{})
    print('OK route' if R and 1<=R['minutesBeforePhoto']<=3 and R['km']>1.5 and R['speed']['avgKmh']==30 and R['src']['live']>0 else 'NG route %s'%R.get('minutesBeforePhoto'))
    print('OK gpsHeading' if h.get('gpsDeg') in range(85,96) and h.get('recordedDeg')==0 and any('方位' in u for u in c['uncertainty']) else 'NG gpsHeading %s'%h)
    pk=c['park']['atPhoto'] or {}
    print('OK park' if pk.get('how')=='button' and '確定' in pk.get('certainty','') else 'NG park %s'%pk)
    w=c['weather'] or {}
    print('OK weather' if w.get('rain',{}).get('h24',{}).get('mm')==2.0 and w['rain']['h72']['mm']==2.0 and 2.5<=w['rain']['lastRainH']<=2.8 and '濡れ' in w['road']['state'] and w['wind']['dirH24']==90 and 'open-meteo' in w['src'] and w.get('recorded') else 'NG weather %s'%w.get('rain'))
    rd=c['road'];print('OK road' if rd['unpaved']['route']['share']>0 and rd['unpaved']['park']['surface']=='gravel' and rd['works']['status']=='記録なし' else 'NG road %s'%rd)
    print('OK timeBand' if c['time']['band']=='夕方' and c['time']['jst'].startswith('2026-11-28 18:41') else 'NG timeBand')
    n0=len(cx);r2=await pg.evaluate("__qa.pbRun('%s')"%F1)
    print('OK noOverwrite' if r2['ctx']['exists']==n0 and r2['ctx']['ok']==0 else 'NG noOverwrite %s'%r2['ctx'])
    # 改ざん・欠落・余分・不正な名前・重複・件数の矛盾
    r=await pg.evaluate("__qa.pbRun('%s')"%F2);st={i['key']:i['result'] for i in r['items']}
    want={'pb-sha':'FAIL','pb-bytes':'FAIL','pb-missing':'FAIL','pb-extra':'FAIL','pb-names':'FAIL','pb-dup':'FAIL','pb-count':'FAIL'}
    print('OK verifyTamper' if all(st.get(k)==v for k,v in want.items()) else 'NG verifyTamper %s'%st)
    print('OK badNameNotRead' if not any('x.jpg' in g and '..' in g for g in GET) else 'NG badNameNotRead')
    wv=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('stwarn'))")
    print('OK warn' if wv and '写真の照合' in wv else 'NG warn %s'%wv)
    print('OK noCtxFromBad' if not any(json.loads(d)['photo']['manifest']['folder']==F2 and json.loads(d)['photo']['storedName'] in('b.jpg','c.jpg') for p_,d in PUT if '/research/ctx/' in p_) else 'NG noCtxFromBad')
    r=await pg.evaluate("__qa.pbRun('../evil')")
    print('OK badFolder' if [i['result'] for i in r['items']]==['FAIL'] else 'NG badFolder')
    print('OK photosUntouched' if not any(ROOT in p_ for p_,_ in PUT) else 'NG photosUntouched')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
