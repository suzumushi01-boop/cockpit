# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-21 総司令「これらにチャレンジしてみよう」：Roads・Isochrones・Geocoding・Map Tiles（オンオフ）・Street View・Aerial View・Air Quality・Pollen・Time Zone
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TOK='b'*64
PLAN=[{'id':1,'u':1,'kind':'car','date':'2026-01-01','title':'t','from':{'name':'家','lat':35.70,'lon':139.98},'stops':[{'name':'海ほたる','lat':35.46,'lon':139.87},{'name':'NY','lat':40.75,'lon':-73.98,'addr':'350 5th Ave, New York, NY'}]}]
TRIP=[{'id':5,'start':1797800000000,'end':1797800900000,'dist':3000,'keep':True,'show':True,'pts':[[35.70+i*0.001,139.98+i*0.001] for i in range(30)]}]
async def run(p,seed,url='https://app/?qa=1'):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  st={'gapi':[],'gsv':0,'tile':[],'own':[]}
  async def route(r):
    u=r.request.url;h={'Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'X-Used,X-Limit,X-Date'}
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    if '/gquota' in u:return await r.fulfill(body=json.dumps({'used':0,'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m'),'needAuth':False,'all':{'gpol':{'used':10,'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}}}),content_type='application/json',headers=h)
    if '/gtile/' in u:st['tile'].append(u);return await r.fulfill(body=b'\x89PNG',content_type='image/png',headers=h)
    if '/gsv' in u:st['gsv']+=1;return await r.fulfill(body=b'\xff\xd8\xff',content_type='image/jpeg',headers={**h,'X-Used':'1','X-Limit':'10000','X-Date':'2024-05'})
    if '/gapi' in u:
      d=json.loads(r.request.post_data);k=d['kind'];st['gapi'].append(k)
      D={'groute':{'routes':[{'distanceMeters':10000,'duration':'900s','staticDuration':'900s'}]},
         'gaq':{'indexes':[{'code':'uaqi','displayName':'Universal AQI','aqi':80,'aqiDisplay':'80','category':'良好','dominantPollutant':'pm25'}]},
         'gpol':{'dailyInfo':[{'date':{'month':12,'day':21},'pollenTypeInfo':[{'displayName':'スギ','indexInfo':{'value':1,'category':'少ない'}}]}]},
         'gtz':{'status':'OK','rawOffset':-18000,'dstOffset':0,'timeZoneId':'America/New_York','timeZoneName':'米国東部標準時'},
         'gisoc':{'isochrone':{'geoJson':{'type':'MultiPolygon','coordinates':[[[[139.8,35.4],[139.9,35.4],[139.9,35.5],[139.8,35.4]]]]}}},
         'groad':{'snappedPoints':[{'location':{'latitude':q[0]+0.00001,'longitude':q[1]}} for q in d.get('path',[])]},
         'ggeo':{'results':[{'geometry':{'location':{'lat':35.1234,'lng':139.5678}}}]},
         'gaerial':{'state':'ACTIVE','uris':{'MP4_MEDIUM':{'landscapeUri':'https://v/aer.mp4'}}},
         'gnear':{'places':[]},'gtext':{'places':[]},'gtoll':{'routes':[{'distanceMeters':10000,'duration':'800s','staticDuration':'800s'}]}}[k]
      return await r.fulfill(body=json.dumps({'kind':k,'data':D,'used':len(st['gapi']),'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
    if 'googleapis.com' in u:st['own'].append(u);return await r.fulfill(body=json.dumps({'dailyInfo':[]}),content_type='application/json',headers=h)
    return await r.abort()
  await pg.route('**/*',route)
  await pg.add_init_script("if(!sessionStorage.getItem('i')&&!sessionStorage.getItem('guest:i')){const S=%s;for(const k in S)localStorage.setItem(k,S[k]);sessionStorage.setItem('i',1);sessionStorage.setItem('guest:i',1)}"%json.dumps(seed))
  await pg.goto(url);await pg.wait_for_timeout(900)
  await pg.evaluate("document.getElementById('go').click();__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}});__qa.gqFetch()");await pg.wait_for_timeout(300)
  return b,pg,st,errs
async def main():
  async with async_playwright() as p:
    E=[]
    b,pg,st,e=await run(p,{'cockpitnav':json.dumps({'gTiles':True}),'cnTok':TOK,'cockpitnav-plans':json.dumps(PLAN),'cockpitnav-trips':json.dumps(TRIP)});E+=e
    C=pg.evaluate
    await C("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(2000)
    t=await C("document.getElementById('prep-body').textContent")
    ok='空気：Universal AQI 80' in t and 'スギ 少ない' in t and '現地時刻' in t and '日本と-14時間' in t and t.count('現地時刻')==1 and '空からの動画' in t
    print('OK airPollenTz' if ok else 'NG airPollenTz %s %s'%(st['gapi'],t[:800]))
    q=await C("[...document.querySelectorAll('.plq tr')].map(r=>r.textContent)")
    print('OK quotaKinds' if all(any(n in x for x in q) for n in ['花粉','空気','時差','何分で行ける範囲','走行記録を道路に合わせる','空からの動画','ストリートビュー','住所→位置']) and any('Google の地図' in x for x in q) and len(q)==14 else 'NG quotaKinds %s'%q)
    # ストリートビュー・空からの動画は押したときだけ
    n=st['gsv'];await C("document.querySelectorAll('.plmore')[0].querySelector('[data-sv]').click()");await pg.wait_for_timeout(500)
    img=await C("!!document.querySelector('#prep-body img[alt=ストリートビュー]')")
    await C("document.querySelectorAll('.plmore')[1].querySelector('[data-aer]').click()");await pg.wait_for_timeout(500)
    vid=await C("(document.querySelector('#prep-body video')||{}).src||''")
    print('OK svAerial' if n==0 and st['gsv']==1 and img and vid.endswith('aer.mp4') and not await C("!!document.querySelectorAll('.plmore')[0].querySelector('[data-aer]')") else 'NG svAerial %s %s %s'%(st['gsv'],img,vid))
    # 範囲：大地図に塗る
    await C("document.querySelectorAll('.plmore')[0].querySelector('[data-iso]').click()");await pg.wait_for_timeout(600)
    r=await C("[document.querySelectorAll('.leaflet-overlay-pane path').length,document.getElementById('sh-prep').hidden]")
    print('OK isochrone' if r[0]>=1 and r[1] and 'gisoc' in st['gapi'] else 'NG isochrone %s %s'%(r,st['gapi']))
    # 道路に合わせる（2回押す）
    await C("document.getElementById('b-hist')&&document.getElementById('b-hist').click()");await pg.wait_for_timeout(300)
    has=await C("!!document.querySelector('[data-act=snap]')")
    await C("document.querySelector('[data-act=snap]').click()");lab=await C("document.querySelector('[data-act=snap]').textContent")
    await C("document.querySelector('[data-act=snap]').click()");await pg.wait_for_timeout(800)
    sn=await C("(__qa.trips().find(t=>t.id===5)||{}).snap")
    print('OK snap' if has and 'Google を1回' in lab and sn and len(sn)>=2 and st['gapi'].count('groad')==1 else 'NG snap %s %s %s'%(has,lab,st['gapi']))
    # 住所→位置は Google から
    g=await C("__qa.fiGeo({addr:'千葉県船橋市本町1-1'})")
    print('OK geocode' if g and abs(g['lat']-35.1234)<1e-6 else 'NG geocode %s'%g)
    # Google の地図（オンのとき候補に入り、画像は中継から・しるし付き）
    names=await C("[...document.querySelectorAll('[data-bsel]')].map(x=>x.dataset.bsel)")
    await C("(()=>{const v=document.querySelector('[data-bsel]');})()")
    print('OK tilesOn' if 'Google 地図' in names and 'Google 航空写真' in names else 'NG tilesOn %s'%names)
    await b.close()
    # オフ（初期）のときは候補に入らない
    b,pg,st,e=await run(p,{'cockpitnav':json.dumps({})});E+=e
    names=await pg.evaluate("[...document.querySelectorAll('[data-bsel]')].map(x=>x.dataset.bsel)")
    print('OK tilesOff' if names and 'Google 地図' not in names and not st['tile'] else 'NG tilesOff %s'%names)
    await b.close()
    # ゲスト・自分のキー：花粉は自分のキーで直接（GET に key）
    b,pg,st,e=await run(p,{'cnMode':'guest','guest:cockpitnav':json.dumps({'gsOwn':1,'gKeyOwn':'K9','gOwnLim':3})});E+=e
    await pg.evaluate("document.getElementById('pl-here-air').click()");await pg.wait_for_timeout(800)
    print('OK guestDirect' if any('pollen.googleapis.com' in x and 'key=K9' in x for x in st['own']) and not st['gapi'] else 'NG guestDirect %s'%st['own'])
    await b.close()
    print('ERR',E[:3])
asyncio.run(main())
