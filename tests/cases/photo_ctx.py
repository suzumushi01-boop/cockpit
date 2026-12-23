import os,json,asyncio,hashlib,datetime as dt
from urllib.parse import urlparse,unquote,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 第043・046号：Photo Bridge の搬送先での独立照合（ファイル名・manifest・読み戻しの三者、manifest の形、受領記録、件数、欠落・余分、大きすぎる写真は保留）と
# 撮影文脈（端末ごとの経路・GPSの進行方向・駐車・72時間の気象と欠測・路面・未舗装路は承認制で範囲の枠だけ送る）・上書きせず一致を確かめる・失敗はやり直す・自動は停車中だけ。データはすべて架空
ROOT='洗車ラボデータ/Test';U='VEZEL_PhotoBridge_%s-2222-3333-4444-555555555555'
F1,F2,F3,F4,F5=[U%x for x in ('11111111','22222222','33333333','44444444','55555555')]
JST=dt.timezone(dt.timedelta(hours=9));T0=int(dt.datetime(2026,11,28,18,41,0,tzinfo=JST).timestamp())
A=b'\xff\xd8photoA'*500;B=b'\xff\xd8photoB'*400;C=b'\xff\xd8photoC'*300
sha=lambda b:hashlib.sha256(b).hexdigest();nm=lambda b:sha(b)+'.jpg'
def ent(b,cd,name=None,bytes_=None):return {'storedName':name or nm(b),'sha256':sha(b),'bytes':len(b) if bytes_ is None else bytes_,**({'creationDate':cd} if cd else {})}
def mf(E,rc=None,uo=None,**kw):return {'schema':'VEZEL-PhotoBridge-export-v1','createdAt':'2026-11-30T00:40:00+09:00','receiptCount':len(E) if rc is None else rc,'uniqueOriginals':len({e['storedName'] for e in E if isinstance(e.get('storedName'),str)}) if uo is None else uo,'entries':E,**kw}
E1=[ent(A,'2026-11-28T18:41:00+09:00'),ent(A,'2026-11-28T18:43:30+09:00'),ent(A,'2026-11-28T18:43:30+09:00'),ent(B,'2026-11-28T18:44:00+09:00'),ent(C,None)]
FS={F1:{nm(A):A,nm(B):B,nm(C):C},F5:{nm(A):A},
    F2:{nm(A):A,nm(B):b'tampered'+B[8:],'extra.jpg':b'zz','x.jpg':A},
    F3:{nm(A):A},F4:{nm(A):A}}
MF={F1:mf(E1),F5:mf([ent(A,'2026-11-28T18:41:00+09:00')]),
    F2:mf([ent(A,None),ent(A,None,bytes_=len(A)+1),ent(B,None),ent(C,None),ent(A,None,name='x.jpg'),ent(A,None,name='../x.jpg')],rc=9,uo=9),
    F3:{'schema':'VEZEL-PhotoBridge-export-v1','receiptCount':3,'uniqueOriginals':1,'entries':[ent(A,None),{**ent(A,None),'bytes':0},{**ent(A,None),'bytes':'12'}]},
    F4:mf([ent(A,None)])}
SIZE={F4:{nm(A):70000000}};MF[F4]['entries'][0]['bytes']=70000000
TRK=[[T0-2400+60*i,35.7000,139.9000+0.0006*i,30,0,10,8,0] for i in range(39)]   # 東へ（記録の方位は北＝0）
TRK2=[[T0-3000+60*i,35.8000,139.8000+0.0006*i,20,90,10,8,0] for i in range(25)]   # 別の端末（離れた場所・少し前に終わる）
PARK={'app':'cockpit-nav-park','ver':1,'ev':[{'id':(T0-60)*1000,'start':T0-60,'end':None,'la':35.7,'lo':139.9228,'acc':8,'how':'button'}]}
S={'put':[],'get':[],'ctx':{},'qafail':False,'drop':'2026-11-26T12:00','roots':None,'osm':[]}
def om(u):
  q=parse_qs(urlparse(u).query);d0=dt.date.fromisoformat(q['start_date'][0]);d1=dt.date.fromisoformat(q['end_date'][0]);T=[];t=dt.datetime(d0.year,d0.month,d0.day)
  while t.date()<=d1:
    x=t.strftime('%Y-%m-%dT%H:00')
    if x!=S['drop']:T.append(x)   # 存在すべき時刻そのものを抜く
    t+=dt.timedelta(hours=1)
  P=[1.0 if x in('2026-11-28T15:00','2026-11-28T16:00') else 0.0 for x in T];n=len(T)
  return {'hourly':{'time':T,'precipitation':P,'temperature_2m':[8]*n,'relative_humidity_2m':[80]*n,'wind_speed_10m':[3]*n,'wind_direction_10m':[90]*n,'wind_gusts_10m':[6]*n}}
async def graph(r):
  u=r.request.url;m=r.request.method;pth=unquote(urlparse(u).path.split('root:',1)[1])
  J=lambda o,s=200:r.fulfill(status=s,body=json.dumps(o),content_type='application/json')
  if m=='PUT':
    S['put'].append(pth);f=pth[:-len(':/content')]
    if f.startswith('/Apps/CockpitNav/qa/') and S['qafail']:return await J({},500)
    if f.startswith('/Apps/CockpitNav/research/ctx/'):
      if f in S['ctx']:return await J({},409)
      S['ctx'][f]=r.request.post_data
      if S.get('onctx'):S['onctx']()
    if f.startswith('/Apps/CockpitNav/qa/'):S.setdefault('qa',[]).append((f,r.request.post_data))
    return await J({'eTag':'e'},201)
  S['get'].append(pth)
  if pth.endswith(':/children'):
    d=pth[:-len(':/children')]
    if d=='/'+ROOT:return await J({'value':[{'name':f,'folder':{}} for f in (S['roots'] or [F1,F2,F3,F4,F5])]})
    for f in FS:
      if d=='/'+ROOT+'/'+f:return await J({'value':[{'name':n,'size':SIZE.get(f,{}).get(n,len(b)),'file':{},'eTag':sha(b)[:8]} for n,b in FS[f].items()]+[{'name':'manifest.json','size':10,'file':{},'eTag':'m'}]})
    if d=='/Apps/CockpitNav/log/2026/11/28':return await J({'value':[{'name':'18-ab12.json'},{'name':'18-zz99.json'}]})
    if d=='/Apps/CockpitNav/log/park':return await J({'value':[{'name':'2026-11-ab12.json'}]})
    return await J({},404)
  if pth.endswith(':/content'):
    f=pth[:-len(':/content')]
    if f in S['ctx']:return await r.fulfill(status=200,body=S['ctx'][f],content_type='application/json')
    for k in FS:
      if f=='/'+ROOT+'/'+k+'/manifest.json':return await J(MF[k])
      for n,b in FS[k].items():
        if f=='/'+ROOT+'/'+k+'/'+n:return await r.fulfill(status=200,body=b,content_type='image/jpeg')
    if f=='/Apps/CockpitNav/log/2026/11/28/18-ab12.json':return await J({'app':'cockpit-nav-log','ver':2,'trk':TRK,'wx':[{'t':T0-300,'T':8.1}]})
    if f=='/Apps/CockpitNav/log/2026/11/28/18-zz99.json':return await J({'app':'cockpit-nav-log','ver':2,'trk':TRK2,'wx':[]})
    if f=='/Apps/CockpitNav/log/park/2026-11-ab12.json':return await J(PARK)
  return await J({},404)
def ctxs(folder):return [(p,json.loads(b)) for p,b in S['ctx'].items() if json.loads(b)['photo']['manifest']['folder']==folder]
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
        S['osm'].append(unquote(u))
        return await r.fulfill(body=json.dumps({'elements':[{'type':'way','tags':{'highway':'track','surface':'gravel'},'geometry':[{'lat':35.7,'lon':139.915},{'lat':35.7,'lon':139.923}]},
          {'type':'way','tags':{'amenity':'parking','surface':'gravel'},'geometry':[{'lat':35.6999,'lon':139.9226},{'lat':35.6999,'lon':139.9230},{'lat':35.7001,'lon':139.9230},{'lat':35.7001,'lon':139.9226},{'lat':35.6999,'lon':139.9226}]}]}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(300)
    await pg.evaluate("document.getElementById('stwarn').hidden=true")
    # 1. 正しい搬送：受入合格・撮影文脈は受領記録ごと
    r=await pg.evaluate("__qa.pbRun('%s')"%F1);st={i['key']:i['result'] for i in r['items']}
    print('OK verifyClean' if r['acceptance']['status']=='合格' and all(st[k]=='PASS' for k in st if k!='pb-ctx') and {'pb-name-sha','pb-entry','pb-receipts','pb-count','pb-sha'}<=set(st) else 'NG verifyClean %s %s'%(r['acceptance'],st))
    qa=S['qa'][-1];qj=json.loads(qa[1])
    print('OK qaSaved' if '/qa/photo/' in qa[0] and qj['kind']=='photo' and qj['acceptance']['status']=='合格' and qj['target']['fingerprint'] else 'NG qaSaved')
    print('OK onlyNewAreas' if all(p_.startswith(('/Apps/CockpitNav/qa/','/Apps/CockpitNav/research/ctx/')) for p_ in S['put']) else 'NG onlyNewAreas')
    print('OK noPosInQa' if '35.70' not in qa[1] and '139.9' not in qa[1] else 'NG noPosInQa')
    cx=ctxs(F1);recA=[c for p_,c in cx if c['photo']['sha256']==sha(A)]
    print('OK instances' if len(recA)==3 and len({c['photo']['instance'] for c in recA})==3 and len({p_ for p_,c in cx if c['photo']['sha256']==sha(A)})==3 and all(c['photo']['sameShaRecords']==3 for c in recA) else 'NG instances %d'%len(recA))
    nt=[(p_,c) for p_,c in cx if c['photo']['sha256']==sha(C)]
    print('OK noTime' if len(nt)==1 and '/ctx/notime/' in nt[0][0] and nt[0][1]['time']['status']=='判定不能' and nt[0][0].endswith('.pc1.json') else 'NG noTime')
    c=[c for p_,c in cx if c['photo']['creationDate']=='2026-11-28T18:41:00+09:00'][0];R=c['route'] or {};h=R.get('heading',{})
    print('OK route' if R and 1<=R['minutesBeforePhoto']<=3 and 1.5<R['km']<2.5 and R['speed']['avgKmh']==30 and R['device']=='ab12' else 'NG route %s'%{k:R.get(k) for k in('km','device','minutesBeforePhoto')})
    print('OK perDevice' if len(R.get('otherDevices',[]))==1 and R['otherDevices'][0]['device']=='zz99' and any('ほかの端末' in u for u in c['uncertainty']) else 'NG perDevice')
    print('OK gpsHeading' if h.get('gpsDeg') in range(85,96) and h.get('recordedDeg')==0 and any('方位' in u for u in c['uncertainty']) else 'NG gpsHeading %s'%h)
    pk=c['park']['atPhoto'] or {};print('OK park' if pk.get('how')=='button' and '確定' in pk.get('certainty','') else 'NG park')
    w=c['weather'] or {}
    print('OK weather' if w.get('rain',{}).get('h24',{}).get('mm')==2.0 and w['rain']['h72']['missingH']==1 and w['missingH']>=1 and 2.5<=w['rain']['lastRainH']<=2.8 and '濡れ' in w['road']['state'] and w['wind']['dirH24']==90 and w.get('recorded') else 'NG weather %s'%w.get('rain'))
    rd=c['road'];print('OK osmOffDefault' if rd['unpaved']['status']=='未実施' and not S['osm'] else 'NG osmOffDefault %s'%rd['unpaved'])
    print('OK timeBand' if c['time']['band']=='夕方' and c['time']['jst'].startswith('2026-11-28 18:41') else 'NG timeBand')
    # 2. 再実行：上書きせず、既にある結果と一致するか確かめる。中身が違えば人の確認へ
    n0=len(cx);r2=await pg.evaluate("__qa.pbRun('%s')"%F1)
    print('OK sameOnRerun' if r2['ctx']['same']==n0 and r2['ctx']['ok']==0 and len(ctxs(F1))==n0 else 'NG sameOnRerun %s'%r2['ctx'])
    k0=[p_ for p_,c in cx if c.get('route')][0];j=json.loads(S['ctx'][k0]);j['route']['km']=99;S['ctx'][k0]=json.dumps(j)
    r3=await pg.evaluate("__qa.pbRun('%s')"%F1);ci=[i for i in r3['items'] if i['key']=='pb-ctx'][0]
    print('OK differs' if r3['ctx']['differs']==1 and ci['result']=='HUMAN_REQUIRED' and json.loads(S['ctx'][k0])['route']['km']==99 else 'NG differs %s'%r3['ctx'])
    # 3. 改ざん・欠落・余分・名前・受領記録の矛盾・件数
    r=await pg.evaluate("__qa.pbRun('%s')"%F2);st={i['key']:i['result'] for i in r['items']}
    want={'pb-name-sha':'FAIL','pb-receipts':'FAIL','pb-count':'FAIL','pb-missing':'FAIL','pb-extra':'FAIL','pb-sha':'FAIL','pb-ctx':'SKIP'}
    print('OK verifyTamper' if all(st.get(k)==v for k,v in want.items()) and r['acceptance']['status']=='不合格' and not ctxs(F2) else 'NG verifyTamper %s'%st)
    print('OK badNameNotRead' if not any(g.endswith('/x.jpg:/content') for g in S['get']) else 'NG badNameNotRead')
    # 4. manifest の必須項目欠落・ゼロバイト・不正な型
    r=await pg.evaluate("__qa.pbRun('%s')"%F3);st={i['key']:i['result'] for i in r['items']}
    print('OK manifestShape' if st.get('pb-manifest')=='FAIL' and r['acceptance']['status']=='不合格' else 'NG manifestShape %s'%st)
    MF[F3]['createdAt']='2026-11-30T00:40:00+09:00';r=await pg.evaluate("__qa.pbRun('%s')"%F3);st={i['key']:i['result'] for i in r['items']}
    print('OK entryShape' if st.get('pb-entry')=='FAIL' and 'bytes' in [i for i in r['items'] if i['key']=='pb-entry'][0]['why'] else 'NG entryShape %s'%st)
    # 5. 大きすぎて計算しなかった写真は合格にしない
    r=await pg.evaluate("__qa.pbRun('%s')"%F4);st={i['key']:i['result'] for i in r['items']}
    print('OK bigBlocked' if st.get('pb-sha')=='BLOCKED' and r['acceptance']['status']=='保留' and not ctxs(F4) else 'NG bigBlocked %s'%st)
    wv=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('stwarn'))");print('OK warn' if wv and '写真の照合' in wv else 'NG warn')
    # 6. 未舗装路：承認したときだけ、範囲の枠だけを送る。近く／走った可能性を分ける。降水が欠けたら路面は判定不能
    await pg.evaluate("__qa.setPref({pbOsm:true})");S['drop']='2026-11-28T17:00'
    r=await pg.evaluate("__qa.pbRun('%s')"%F5);c=ctxs(F5)[0][1];up=c['road']['unpaved']
    print('OK osmBboxOnly' if S['osm'] and all('139.9006' not in q and '35.7000,139.9' not in q for q in S['osm']) and up.get('sent',{}).get('bbox')==[35.7,139.9,35.71,139.93] else 'NG osmBboxOnly %s'%up.get('sent'))
    print('OK nearVsOn' if up['route']['nearShare']>0 and 0<up['route']['likelyOnShare']<=up['route']['nearShare'] and up['park']['surface']=='gravel' else 'NG nearVsOn %s'%up)
    print('OK roadUnknown' if '判定不能' in c['weather']['road']['state'] else 'NG roadUnknown %s'%c['weather']['road'])
    # 7. 保存に失敗したら次の機会にやり直す。完了して変わっていなければ省く
    S['roots']=[F1];S['qafail']=True;await pg.evaluate("__qa.pbRun('%s')"%F1);S['qafail']=False
    g0=sum(1 for g in S['get'] if g.endswith(nm(B)+':/content'));await pg.evaluate("__qa.pbScan(false)");g1=sum(1 for g in S['get'] if g.endswith(nm(B)+':/content'))
    j=json.loads(S['ctx'][k0]);j['route']['km']=R['km'];S['ctx'][k0]=json.dumps(j)   # 不一致を戻す
    await pg.evaluate("__qa.pbScan(false)");g2=sum(1 for g in S['get'] if g.endswith(nm(B)+':/content'));await pg.evaluate("__qa.pbScan(false)");g3=sum(1 for g in S['get'] if g.endswith(nm(B)+':/content'))
    print('OK retryAfterFail' if g1==g0+1 else 'NG retryAfterFail %d %d'%(g0,g1))
    print('OK skipWhenDone' if g3==g2 else 'NG skipWhenDone %d %d'%(g2,g3))
    # 8. 自動の照合は停車中だけ
    a=await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:40}),__qa.pbAutoOk()");b2=await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:0}),__qa.pbAutoOk()");c2=await pg.evaluate("__qa.setSt({gps:true,acc:null,spd:0}),__qa.pbAutoOk()");d2=await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:null}),__qa.pbAutoOk()")
    print('OK autoStopped' if not a and b2 and not c2 and not d2 else 'NG autoStopped %s'%[a,b2,c2,d2])
    # 手動でも走行中は始めない。撮影文脈を作っている途中で走り出したら中断し、止まったら再開する（第050号）
    await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:40})");n0=len(S['put']);r=await pg.evaluate("__qa.pbRun('%s')"%F5)
    print('OK manualBlockedMoving' if r.get('held') and len(S['put'])==n0 else 'NG manualBlockedMoving %s'%r)
    await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:0})");F6=U%'66666666';FS[F6]={nm(A):A,nm(B):B};MF[F6]=mf([ent(A,'2026-11-28T18:41:00+09:00'),ent(B,'2026-11-28T18:44:00+09:00')])
    S['onctx']=lambda:asyncio.ensure_future(pg.evaluate("__qa.setSt({spd:30})"))
    r=await pg.evaluate("__qa.pbRun('%s')"%F6);ci=[i for i in r['items'] if i['key']=='pb-ctx'][0];S['onctx']=None
    print('OK interrupt' if r['ctx'].get('held',0)>=1 and ci['result']=='BLOCKED' and r['done'] is False else 'NG interrupt %s %s'%(r['ctx'],ci['result']))
    await pg.evaluate("__qa.setSt({spd:0})");r=await pg.evaluate("__qa.pbRun('%s')"%F6)
    print('OK resume' if r['done'] and len(ctxs(F6))==2 else 'NG resume %s'%r['ctx'])
    # 2026-12-23「事務所にいても出た」：中身が変わらない同じ不合格は、自動では2回目から知らせない。手動なら出す
    await pg.evaluate("__qa.setSt({gps:true,acc:10,spd:0});document.getElementById('stwarn').hidden=true");await pg.evaluate("__qa.pbRun('%s')"%F2)
    w1=await pg.evaluate("!document.getElementById('stwarn').hidden");await pg.evaluate("__qa.pbRun('%s',{manual:true})"%F2);w2=await pg.evaluate("!document.getElementById('stwarn').hidden")
    print('OK warnOnce' if not w1 and w2 else 'NG warnOnce %s %s'%(w1,w2))
    # 2026-12-23 総司令（電車で走っていて「見つかりません」）：見つからない理由を分けて出す。前回の結果は開き直しても見られる
    await pg.evaluate("__qa.setSt({spd:60})");await pg.evaluate("document.getElementById('pb-go').click()");await pg.wait_for_timeout(300)
    t1=await pg.evaluate("document.getElementById('pb-st').textContent")
    await pg.evaluate("__qa.setSt({spd:0})");sv=await pg.evaluate("(()=>{const v=document.getElementById('pb-root');const o=v.value;v.value='ないフォルダ';v.dispatchEvent(new Event('change'));return o})()")
    await pg.evaluate("document.getElementById('pb-go').click()");await pg.wait_for_timeout(800)
    t2=await pg.evaluate("document.getElementById('pb-st').textContent")
    await pg.evaluate("(o=>{const v=document.getElementById('pb-root');v.value=o;v.dispatchEvent(new Event('change'))})(%s)"%json.dumps(sv))
    last=await pg.evaluate("JSON.parse(localStorage.getItem('pbLast')||'null')")
    print('OK pbWhy' if '走行中' in t1 and 'ないフォルダ' in t2 and 'ありません' in t2 and last and '受入' in last['t'] else 'NG pbWhy %s | %s | %s'%(t1,t2,last and last['t'][:40]))
    print('OK photosUntouched' if not any(ROOT in p_ for p_ in S['put']) else 'NG photosUntouched')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
