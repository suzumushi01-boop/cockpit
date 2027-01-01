# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-29 総司令「目的地を選んだら五つ候補を出して選べるように」「出発時間によって渋滞予測を加味して所要時間がどう変化するのか、使用するICを変えたり使う道を変えたり」
#   「使いたい道路をつかんで左右に動かすと、その先に近い地点を通るよう経路選択をやり直して」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
def enc(P):
  o='';pl=0;pn=0
  for la,lo in P:
    for v,pv in ((round(la*1e5),pl),(round(lo*1e5),pn)):
      d=v-pv;d=~(d<<1) if d<0 else d<<1
      while d>=0x20:o+=chr((0x20|(d&0x1f))+63);d>>=5
      o+=chr(d+63)
    pl=round(la*1e5);pn=round(lo*1e5)
  return o
def line(a,b,n=40,bend=0):return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n+bend*(1-abs(2*i/n-1))) for i in range(n+1)]
O=(35.70,139.98);D=(36.45,140.00)
def R(P,km,t,s,fee=None,desc='',steps=None):
  r={'distanceMeters':km*1000,'duration':'%ds'%t,'staticDuration':'%ds'%s,'polyline':{'encodedPolyline':enc(P)},'description':desc}
  if fee is not None:r['travelAdvisory']={'tollInfo':{'estimatedPrice':[{'currencyCode':'JPY','units':str(fee)}]}}
  if steps:r['legs']=[{'steps':steps}]
  return r
ST=[{'navigationInstruction':{'maneuver':'DEPART','instructions':'北へ'},'staticDuration':'360s','startLocation':{'latLng':{'latitude':35.70,'longitude':139.98}}},
    {'navigationInstruction':{'maneuver':'RAMP_RIGHT','instructions':'花輪IC から 京葉道路 に入る'},'staticDuration':'6000s','startLocation':{'latLng':{'latitude':35.72,'longitude':139.98}}},
    {'navigationInstruction':{'maneuver':'RAMP_LEFT','instructions':'真岡IC で 出る'},'staticDuration':'900s','startLocation':{'latLng':{'latitude':36.40,'longitude':140.00}}}]
OVP={'elements':[{'type':'node','id':1,'lat':35.73,'lon':139.99,'tags':{'highway':'motorway_junction','name':'穴川IC'}},{'type':'node','id':2,'lat':35.74,'lon':139.97,'tags':{'highway':'motorway_junction','name':'宮野木JCT'}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    st={'gapi':[]}
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/gquota' in u:
        A={k:{'used':0,'limit':v,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')} for k,v in {'gplace':1000,'groute':5000,'gtoll':1000}.items()}
        return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
      if '/gapi' in u:
        d=json.loads(r.request.post_data);st['gapi'].append(d);k=d['kind']
        if k=='gtoll' and d.get('v'):data={'routes':[R(line(O,D,40,-0.03),148,7400,7200,3000,'京葉道路',ST)]}
        elif k=='gtoll':data={'routes':[R(line(O,D,40,-0.05),152,7500,7300,3320,'京葉道路/東京外環自動車道',ST),R(line(O,D,40,-0.02),126,9600,9400,1000,'国道4号')]}
        elif k=='groute' and d.get('tr') and not d.get('det'):
          r0=R(line(O,D,40,0.06),100,11000,9500,None,'');r0['travelAdvisory']={'speedReadingIntervals':[{'startPolylinePointIndex':5,'endPolylinePointIndex':15,'speed':'TRAFFIC_JAM'},{'startPolylinePointIndex':20,'endPolylinePointIndex':24,'speed':'SLOW'}]};data={'routes':[r0]}
        elif k=='groute' and d.get('v') and len(d['v'])==4 and d.get('det'):data={'routes':[R(line(O,D,40,0.15),118,10400,10000,None,'国道4号')]}
        elif k=='groute' and d.get('dep') and d.get('vv') and not d.get('det'):
          from datetime import datetime;hh=datetime.fromisoformat(d['dep'].replace('Z','+00:00')).hour
          data={'routes':[{'distanceMeters':100000,'duration':'%ds'%(9000+hh*60),'staticDuration':'9000s'}]}
        elif k=='groute' and d.get('v'):data={'routes':[R(line(O,D,40,0.04),104,9900,9600,None,'県道8号',None)]}
        elif k=='groute':data={'routes':[R(line(O,D,40,0.01),102,9700,9500,None,'県道8号線/国道16号線'),R(line(O,D,40,0.06),100,9800,9500,None,'国道294号')]}
        else:data={}
        return await r.fulfill(body=json.dumps({'kind':k,'data':data,'used':1,'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      if 'motorway_junction' in u:return await r.fulfill(body=json.dumps(OVP),content_type='application/json',headers=h)
      if 'router.project-osrm.org' in u:
        pts=u.split('/driving/')[1].split('?')[0].split(';')
        if len(pts)==3 and float(pts[1].split(',')[0])<139.99 and st.get('corr',0)<1:
          st['corr']=st.get('corr',0)+1;P=line(O,D,40,-0.15)
          return await r.fulfill(body=json.dumps({'code':'Ok','routes':[{'distance':118000,'duration':9000,'geometry':{'coordinates':[[q[1],q[0]] for q in P]},'legs':[{'steps':[]}]}]}),content_type='application/json',headers=h)
        if len(pts)==3:
          P=line(O,D,40,0.15)
          return await r.fulfill(body=json.dumps({'code':'Ok','routes':[{'distance':118000,'duration':9100,'geometry':{'coordinates':[[q[1],q[0]] for q in P]},'legs':[{'steps':[]}]}]}),content_type='application/json',headers=h)
        return await r.fulfill(body=json.dumps({'code':'Ok','routes':[]}),content_type='application/json',headers=h)
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',JSON.stringify({gplace:true}));sessionStorage.setItem('i',1)}")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("__qa.gqFetch()");await pg.wait_for_timeout(200)
    ok=await E("__qa.navTo({name:'お墓 入口',lat:36.45,lon:140.00})");await pg.wait_for_timeout(500)
    a=await E("""(()=>{const R=__qa.rsQ();return{ok:true,vis:!document.getElementById('sh-rs').hidden,lb:R.c.map(c=>c.lb),guide:!!__qa.guide(),tabs:[...document.querySelectorAll('.rs-tab')].map(b=>b.textContent),ic:[...document.querySelectorAll('.rs-tl td')].map(t=>t.textContent).join('|'),desc:(document.querySelector('.rs-desc')||{}).textContent}})()""")
    ks=[x['kind']+(':alt' if x.get('alt') else '')+(':avoid' if x.get('avoid') else '') for x in st['gapi']]
    print('OK five' if a['vis'] and a['lb'][:4]==['推奨','無料','高速','推2'] and len(a['lb'])>=4 and sorted([k for k in ks if ':alt' in k])==['groute:alt:avoid','gtoll:alt'] else 'NG five %s %s'%(a,ks))
    cr=[x for x in st['gapi'] if x.get('vv') and len(x.get('v',[]))==4 and x.get('det')]
    cc=await E("__qa.rsQ().c.filter(c=>c.corr).length")
    print('OK corridor' if cr and cc>=1 and all(x.get('tr') for x in st['gapi'] if x.get('alt')) else 'NG corridor %s %s'%(cr,cc))
    await E("document.querySelector('.rs-tab:nth-child(3)').click()");await pg.wait_for_timeout(200)
    c=await E("""(()=>({ic:[...document.querySelectorAll('.rs-tl td')].map(t=>t.textContent).join('|'),tab:document.querySelector('.rs-tab.on').textContent,others:[...document.querySelectorAll('.rs-tab:not(.on) b')].map(b=>b.textContent)}))()""")
    print('OK hwIC' if '花輪IC' in c['ic'] and '真岡IC' in c['ic'] and '3,320円' in c['tab'] and '2時間5分' in c['tab'] and any(o.startswith('+') for o in c['others']) else 'NG hwIC %s'%c)
    n0=len(st['gapi']);await E("(()=>{const s=document.getElementById('rs-sl');s.value='8';s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))})()");await pg.wait_for_timeout(600)
    q=st['gapi'][n0:];sl=await E("({r:document.getElementById('rs-slr').textContent,lab:document.getElementById('rs-slv').textContent,red:document.querySelectorAll('path[stroke=\"#e53935\"]').length,org:document.querySelectorAll('path[stroke=\"#ff9800\"]').length})")
    print('OK slider' if len(q)==1 and q[0].get('tr') and q[0].get('dep') and '渋滞1か所' in sl['r'] and 'のろのろ1か所' in sl['r'] and '+2時間' in sl['lab'] and sl['red']>=1 and sl['org']>=1 else 'NG slider %s %s'%(q,sl))
    await E("(()=>{const s=document.getElementById('rs-sl');s.value='0';s.dispatchEvent(new Event('change',{bubbles:true}))})()");await pg.wait_for_timeout(200)
    n0=len(st['gapi']);await E("document.querySelector('[data-rsgr]').click()");await pg.wait_for_timeout(2500)
    g=await E("({bars:document.querySelectorAll('[data-rsgt]').length})")
    print('OK graph' if g['bars']>=12 and len(st['gapi'])-n0==12 else 'NG graph %s %d'%(g,len(st['gapi'])-n0))
    n0=len(st['gapi']);await E("document.querySelector('[data-rsdep=\"60\"]').click()");await pg.wait_for_timeout(600)
    dd=[x for x in st['gapi'][n0:] if x.get('dep') and x.get('alt')]
    print('OK depart' if len(dd)==2 and __import__('re').match(r'\d{4}-',dd[0]['dep']) else 'NG depart %s'%st['gapi'][n0:])
    await E("document.querySelector('[data-rsday]').click()");await pg.wait_for_timeout(100)
    await E("(()=>{document.getElementById('rs-h').value='9';document.getElementById('rs-mi').value='35';document.getElementById('rs-mi').dispatchEvent(new Event('change',{bubbles:true}))})()")
    cx=await E("document.querySelector('.rs-ctx').textContent")
    n0=len(st['gapi']);await E("document.querySelector('[data-rsdt]').click()");await pg.wait_for_timeout(700)
    exp=await E("(()=>{const d=new Date();d.setDate(d.getDate()+1);d.setHours(9,35,0,0);return new Date(Math.round(d.getTime()/900000)*900000).toISOString()})()")
    dd=[x.get('dep') for x in st['gapi'][n0:] if x.get('alt')]
    cx2=await E("document.querySelector('.rs-ctx').textContent")
    print('OK anyTime' if len(dd)==2 and dd[0]==exp and '9:35発' in cx and ('平日' in cx2 or '休日' in cx2) and '9:35発' in cx2 else 'NG anyTime %s %s %s %s'%(dd,exp,cx,cx2))
    await E("document.querySelector('.rs-tab:nth-child(3)').click()");await pg.wait_for_timeout(200)
    await E("document.querySelector('[data-rsic=\"in\"]').click()");await pg.wait_for_timeout(800)
    l=await E("[...document.querySelectorAll('[data-rsicp]')].map(b=>b.textContent)")
    n0=len(st['gapi']);await E("document.querySelector('[data-rsicp]').click()");await pg.wait_for_timeout(600)
    q=st['gapi'][n0:]
    print('OK icChange' if l and '穴川IC' in l[0] and not any('JCT' in x for x in l) and q and q[0]['kind']=='gtoll' and q[0].get('vv') and abs(q[0]['v'][0][0]-35.73)<1e-3 and 'JCT' not in json.dumps(l) else 'NG icChange %s %s'%(l,q))
    await E("document.querySelector('.rs-tab:nth-child(2)').click()");await pg.wait_for_timeout(300)
    pt=await E("(()=>{const s=__qa.rsQ().c[__qa.rsQ().sel];return __qa.rsPt(s.P[12])})()")
    n0=len(st['gapi']);await pg.mouse.move(pt[0],pt[1]);await pg.mouse.down();await pg.mouse.move(pt[0]+30,pt[1],steps=4);await pg.mouse.move(pt[0]+50,pt[1],steps=4);await pg.mouse.up();await pg.wait_for_timeout(600)
    q=st['gapi'][n0:];s=await E("(()=>{const s=__qa.rsQ().c[__qa.rsQ().sel];return{via:s.via&&s.via.length,km:s.km,lb:s.lb}})()")
    print('OK dragRoad' if q and q[0]['kind']=='groute' and q[0].get('vv') and len(q[0].get('v',[]))==1 and s['via']==1 and s['km']==104 else 'NG dragRoad %s %s'%(q,s))
    await E("document.querySelector('[data-rsst=\"5\"]').click()");await pg.wait_for_timeout(200)
    m=await E("__qa.rsmAll().map(r=>({star:r.star,mod:r.mod,n:r.sig.length,off:r.ctx.off,lb:r.lb}))")
    st2=await E("document.querySelector('.rs-rt').textContent")
    print('OK rate' if len(m)==1 and m[0]['star']==5 and m[0]['mod']==1 and m[0]['n']==30 and '休日' in st2 or (len(m)==1 and m[0]['star']==5 and m[0]['mod']==1 and '平日' in st2) else 'NG rate %s %s'%(m,st2))
    # 2027-01-02 総司令「目的地を設定した後、スクロールして一番下の確定ボタンを押すのは負担」：ルート案内開始は下に固定（いちばん上にいても見える）・右下の ✕ は重ねない
    await pg.wait_for_timeout(600)
    sk=await E("(()=>{const q=document.querySelector('#sh-rs .shin');if(q)q.scrollTop=0;const b=document.querySelector('[data-rsgo]').getBoundingClientRect();return[Math.round(b.bottom),innerHeight,document.getElementById('sh-fab').hidden]})()")
    print('OK stickyGo' if sk[0]<=sk[1] and sk[0]>sk[1]-200 and sk[2] else 'NG stickyGo %s'%sk)
    await E("document.querySelector('[data-rsgo]').click()");await pg.wait_for_timeout(800)
    gd=await E("(()=>{const g=__qa.guide();return g?{nav:!!g.nav,lb:g.nav&&g.nav.route,n:g.P.length}:null})()")
    print('OK start' if gd and gd['nav'] and gd['lb']=='無料' and gd['n']>=30 and await E("document.getElementById('sh-rs').hidden") else 'NG start %s'%gd)
    await E("__qa.guide()&&0");await E("(()=>{const g=__qa.guide();g.nav.t0=Date.now()-40*60000;__qa.rsArrive(g.nav)})()");await pg.wait_for_timeout(200)
    v=await E("(()=>{const e=document.getElementById('rs-rate');return e&&!e.hidden?e.textContent:''})()")
    await E("document.querySelector('[data-rsrate=\"4\"]').click()")
    m=await E("__qa.rsmAll().map(r=>({star:r.star,m:r.m,drv:r.drv}))")
    print('OK arrive' if 'この道はどうでしたか' in v and len(m)==2 and m[1]['star']==4 and m[1]['m']==40 and m[1]['drv']==1 else 'NG arrive %s %s'%(v,m))
    # 次の検索：★の高い覚えた道（ずらした道）が候補にないので1本足す
    await E("__qa.stopGuide&&__qa.stopGuide()");n0=len(st['gapi'])
    await E("(()=>{const g=__qa.guide();if(g)document.getElementById('b-stop')&&0})()")
    await E("(()=>{const A=__qa.rsmAll(),r=JSON.parse(JSON.stringify(A[1]));r.id='far';r.u=Date.now();r.star=5;r.via=[];r.sig=r.sig.map((p,i)=>[p[0],+(p[1]+0.15*(1-Math.abs(2*i/29-1))).toFixed(3)]);A.push(r);localStorage.setItem('cockpitnav-rsmem',JSON.stringify(A))})()")
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");r2=await E("__qa.navTo({name:'お墓 入口',lat:36.45,lon:140.00},{})");await pg.wait_for_timeout(800)
    q=[x for x in st['gapi'][n0:] if x.get('vv')];lb=await E("__qa.rsQ().c.map(c=>c.lb+(c.L&&c.L.star?'★'+c.L.star.toFixed(0):''))")
    print('OK memRoute' if q and any('覚えた' in x for x in lb) else 'NG memRoute %s %s'%(q,lb))
    await E("document.getElementById('rs-x').click()");await E("__qa.pref().walk=true");await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("__qa.navTo({name:'お墓 入口',lat:36.45,lon:140.00},{})");await pg.wait_for_timeout(800)
    w=await E("({vis:!document.getElementById('sh-rs').hidden,note:!!document.querySelector('[data-rswalk]'),dbg:document.getElementById('rs-b').textContent.includes('ほかの道：地図から')})")
    await E("document.querySelector('[data-rsgo]').click()");await pg.wait_for_timeout(600)
    wk=await E("__qa.pref().walk")
    print('OK walkCard' if w['vis'] and w['note'] and w['dbg'] and not wk else 'NG walkCard %s %s'%(w,wk))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
