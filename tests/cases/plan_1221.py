# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-21 総司令「本日の運行予定クルマ版と、行き先予定公共交通機関版に登録。Google で途中や行き先、近くのイベントや人気店、人気スポットも。
#   通勤経路内の情報もしっかり。運行予定レポートのページから見られるように。上限管理は厳格に、あと何回かも表示。月替わりには表示もリセット」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
DL=[{'name':'総武線快速','company':'JR東日本'},{'name':'銀座線','company':'東京メトロ'}]
async def mk(p,seed,url='https://app/?qa=1',lim=None):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  st={'gapi':[],'own':[]}
  async def route(r):
    u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    if '/gquota' in u:
      A={k:{'used':0,'limit':v,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')} for k,v in {'gplace':1000,'groute':5000,'gnear':5000,'gtext':5000}.items()}
      A['gtext']={'used':4990,'limit':5000,'month':'2000-01'}
      return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
    if '/gapi' in u:
      d=json.loads(r.request.post_data);st['gapi'].append(d);k=d['kind']
      if lim and k==lim:return await r.fulfill(status=429,body=json.dumps({'error':'limit','kind':k,'used':5000,'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      n=len([x for x in st['gapi'] if x['kind']==k])
      if k not in ('groute','gnear','gtext'):data={}
      elif k=='groute':data={'routes':[{'distanceMeters':23400,'duration':'2400s','staticDuration':'1800s','polyline':{'encodedPolyline':'_p~iF~ps|U'}}]}
      else:
        nm={'gnear':'人気の店' if d.get('t')=='food' else '人気の公園','gtext':'イベントホール' if 'c' in d else '途中の展望台'}[k]
        data={'places':[{'displayName':{'text':nm},'formattedAddress':'日本、〒100-0001 東京都','location':{'latitude':35.6,'longitude':139.7},'primaryTypeDisplayName':{'text':'種類'}}]}
      return await r.fulfill(body=json.dumps({'kind':k,'data':data,'used':n,'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
    if 'googleapis.com' in u:
      st['own'].append(u);return await r.fulfill(body=json.dumps({'places':[{'displayName':{'text':'自分キーの店'},'location':{'latitude':35.6,'longitude':139.7}}],'routes':[{'distanceMeters':1000,'duration':'60s','staticDuration':'60s'}]}),content_type='application/json',headers=h)
    if 'nominatim' in u:return await r.fulfill(body='[{"name":"海ほたる","display_name":"海ほたる, 木更津市","lat":"35.46","lon":"139.87"}]',content_type='application/json',headers=h)
    if 'delay.json' in u or u.endswith('/delay'):return await r.fulfill(body=json.dumps(DL),content_type='application/json',headers=h)
    if 'msearch.gsi' in u:return await r.fulfill(body='[]',content_type='application/json',headers=h)
    return await r.abort()
  await pg.route('**/*',route)
  await pg.add_init_script("if(!sessionStorage.getItem('i')&&!sessionStorage.getItem('guest:i')){const S=%s;for(const k in S)localStorage.setItem(k,S[k]);sessionStorage.setItem('i',1);sessionStorage.setItem('guest:i',1)}"%json.dumps(seed))
  await pg.goto(url);await pg.wait_for_timeout(900)
  await pg.evaluate("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(200)
  await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
  await pg.evaluate("__qa.gqFetch()");await pg.wait_for_timeout(200)
  return b,pg,st,errs
C=lambda pg,js:pg.evaluate(js)
async def main():
  async with async_playwright() as p:
    E=[]
    seed={'cockpitnav':json.dumps({'gplace':False,'trRoute':{'from':'東船橋','via':['津田沼'],'to':'品川','i':0},'trLines':''})}
    b,pg,st,e=await mk(p,seed);E+=e
    # クルマの予定を作る（無料の検索で行き先を探す）
    await C(pg,"document.getElementById('b-plan').click()")
    await C(pg,"document.getElementById('pl-new-car').click()")
    await C(pg,"document.getElementById('pl-q').value='海ほたる';document.getElementById('pl-find').click()");await pg.wait_for_timeout(600)
    await C(pg,"document.querySelector('[data-plpick]').click()")
    await C(pg,"document.getElementById('pl-title').value='ドライブ';document.getElementById('pl-save').click()");await pg.wait_for_timeout(200)
    r=await C(pg,"[__qa.plAll().length,__qa.plAll()[0].stops[0].name,document.getElementById('b-plan').textContent,document.getElementById('pl-list').textContent.includes('本日の運行予定')]")
    print('OK carPlan' if r[0]==1 and r[1]=='海ほたる' and '今日1' in r[2] and r[3] else 'NG carPlan %s'%r)
    # Google を使う設定でレポート
    await C(pg,"(()=>{const c=document.getElementById('gq-g');c.checked=true;c.dispatchEvent(new Event('change'))})()")
    await C(pg,"__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(1500)
    t=await C(pg,"document.getElementById('prep-body').textContent")
    ks=[x['kind']+':'+(x.get('t') or x.get('q') or '') for x in st['gapi']]
    ok=('23.4 km' in t and '約40分' in t and '+10分' in t and '人気の店' in t and '人気の公園' in t and 'イベントホール' in t and '途中の展望台' in t and 'groute:' in ks and 'gtext:人気の観光スポット' in ks)
    print('OK carReport' if ok else 'NG carReport %s %s'%(ks,t[:600]))
    # 月が替わった種類（gtext の月が古い）は残りが上限に戻って見える／使った分は減って見える
    q=await C(pg,"[...document.querySelectorAll('.plq tr')].map(r=>r.textContent.replace(/\\s+/g,' '))")
    print('OK quotaTable' if len(q)>=4 and any('近くの人気の場所' in x and '4998' in x for x in q) and any('イベント会場' in x and ('4998' in x or '5000' in x) for x in q) else 'NG quotaTable %s'%q)
    # 同じレポートをもう一度：覚えた結果で、Google に問い合わせない
    n=len(st['gapi']);await C(pg,"__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(1000)
    t2=await C(pg,"document.getElementById('prep-body').textContent")
    print('OK cached' if len(st['gapi'])==n and '人気の店' in t2 else 'NG cached %d %d'%(n,len(st['gapi'])))
    # 公共交通機関：通勤経路を入れる・路線の遅延
    await C(pg,"document.getElementById('sh-prep').hidden=true;document.getElementById('b-plan').click();document.getElementById('pl-new-pt').click()")
    await C(pg,"document.getElementById('pl-commute').click();document.getElementById('pl-lines').value='総武線、横須賀線'")
    r=await C(pg,"[document.getElementById('pl-from').value,document.getElementById('pl-via').value,document.getElementById('pl-to').value,document.getElementById('pl-title').value]")
    await C(pg,"document.getElementById('pl-save').click()");await pg.wait_for_timeout(800)
    P=await C(pg,"__qa.plAll().find(p=>p.kind==='pt')")
    pe=await C(pg,"__qa.plReport(__qa.plAll().find(p=>p.kind==='pt')).then(()=>'ok',e=>String(e))");await pg.wait_for_timeout(1800)
    if pe!='ok':print('PE',pe)
    t=await C(pg,"document.getElementById('prep-body').textContent")
    ok=r==['東船橋','津田沼','品川','通勤'] and P and P['stops'][0]['name']=='品川' and '総武線快速' in t and '銀座線' not in t and '東船橋 → 津田沼 → 品川' in t and '日本の電車' in t
    print('OK ptPlan' if ok else 'NG ptPlan %s %s %s'%(r,P,t[:500]))
    await b.close()
    # 上限：中継が「使い切り」と返したら止めて、そう出す
    b,pg,st,e=await mk(p,{'cockpitnav':json.dumps({}),'cockpitnav-plans':json.dumps([{'id':1,'u':1,'kind':'car','date':'2026-01-01','title':'t','stops':[{'name':'A','lat':35.5,'lon':139.5}],'from':None}])},lim='gnear');E+=e
    await C(pg,"__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(1500)
    t=await C(pg,"document.getElementById('prep-body').textContent")
    print('OK limit' if '今月の無料分を使い切りました' in t and 'イベントホール' in t else 'NG limit %s'%t[:400])
    await b.close()
    # ゲスト・自分のキー：直接・種類ごとに数えて上限で止める
    b,pg,st,e=await mk(p,{'cnMode':'guest','guest:cockpitnav':json.dumps({'gsOwn':1,'gKeyOwn':'K1','gOwnLim':2}),'guest:cockpitnav-plans':json.dumps([{'id':1,'u':1,'kind':'car','date':'2026-01-01','title':'t','stops':[{'name':'A','lat':35.5,'lon':139.5},{'name':'B','lat':35.6,'lon':139.6}],'from':None}])},url='https://app/?qa=1');E+=e
    await C(pg,"__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(2500)
    c=await C(pg,"JSON.parse(localStorage.getItem('cockpitnav-gown'))")
    t=await C(pg,"document.getElementById('prep-body').textContent")
    print('OK guestOwn' if not st['gapi'] and c['k'].get('gnear')==2 and c['k'].get('groute')==2 and '今月の無料分を使い切りました' in t else 'NG guestOwn %s %s'%(c,len(st['own'])))
    await b.close()
    print('ERR',E[:3])
asyncio.run(main())
