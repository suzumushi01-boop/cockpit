# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-21 総司令「検索結果はすぐに見れるアーカイブに残しておけるように。検索前にアーカイブを見ることもあるだろうから。あんまり変わらないと思うし」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PLAN=[{'id':1,'u':1,'kind':'car','date':'2026-01-01','title':'t','stops':[{'name':'海ほたる','lat':35.46,'lon':139.87}],'from':{'name':'家','lat':35.70,'lon':139.98}}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    st={'gplace':0,'gapi':[]}
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/gquota' in u:return await r.fulfill(body=json.dumps({'used':0,'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m'),'needAuth':False}),content_type='application/json',headers=h)
      if '/gplace' in u:
        st['gplace']+=1;return await r.fulfill(body=json.dumps({'places':[{'name':'オートバックス船橋','addr':'千葉県','lat':35.7,'lon':139.9}],'used':st['gplace'],'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      if '/gapi' in u:
        d=json.loads(r.request.post_data);st['gapi'].append(d['kind']);k=d['kind']
        data={'routes':[{'distanceMeters':23400,'duration':'2400s','staticDuration':'1800s','polyline':{'encodedPolyline':'_p~iF~ps|U'}}]} if k=='groute' else {'places':[{'displayName':{'text':'%s-%d'%(k,len(st['gapi']))},'location':{'latitude':35.5,'longitude':139.8}}]}
        return await r.fulfill(body=json.dumps({'kind':k,'data':data,'used':len(st['gapi']),'limit':5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      if 'msearch.gsi' in u or 'nominatim' in u:return await r.fulfill(body='[]',content_type='application/json',headers=h)
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav-plans',%s)}"%json.dumps(json.dumps(PLAN)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=lambda js:pg.evaluate(js)
    await E("document.getElementById('go').click();__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}});__qa.gqFetch()");await pg.wait_for_timeout(300)
    # 検索：2回目はアーカイブ（Google に問い合わせない）
    a=await E("__qa.searchPlace('オートバックス').then(R=>R[0].name)");b2=await E("__qa.searchPlace('オートバックス').then(R=>R[0].name)")
    print('OK searchArc' if a==b2=='オートバックス船橋' and st['gplace']==1 else 'NG searchArc %s %s %s'%(a,b2,st))
    # レポート：1回目は調べる、2回目はアーカイブ、🔄で新しく
    await E("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(1500);n1=len(st['gapi'])
    await E("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(800);n2=len(st['gapi'])
    t=await E("document.getElementById('prep-body').textContent")
    await E("document.getElementById('prep-fresh').click()");await pg.wait_for_timeout(1500);n3=len(st['gapi'])
    print('OK reportArc' if n1>=5 and n2==n1 and n3==2*n1 and '📚 アーカイブ' in t and 'gnear-' in t else 'NG reportArc %s %s %s %s'%(n1,n2,n3,t[:300]))
    # Google を使わない設定でも、アーカイブは見られる
    await E("(()=>{const c=document.getElementById('gq-f');c.checked=true;c.dispatchEvent(new Event('change'))})()")
    await E("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(800)
    t=await E("document.getElementById('prep-body').textContent")
    print('OK arcWhenOff' if len(st['gapi'])==n3 and 'gnear-' in t and '23.4 km' in t else 'NG arcWhenOff %s'%t[:300])
    # 運行予定の画面から一覧で見られる（道順は一覧に出さない）
    await E("document.getElementById('sh-prep').hidden=true;document.getElementById('b-plan').click();document.getElementById('pl-arcbtn').click()");await pg.wait_for_timeout(200)
    L=await E("[...document.querySelectorAll('#pl-arc details.arc summary')].map(x=>x.textContent)")
    ok=any('「オートバックス」の検索' in x for x in L) and any('海ほたる の近くの人気店' in x for x in L) and any('途中の人気スポット' in x for x in L) and not any('→ 海ほたる' in x and '途中' not in x for x in L)
    print('OK arcList' if ok else 'NG arcList %s'%L)
    # 開き直しても残る
    await pg.reload();await pg.wait_for_timeout(800)
    k=await E("Object.keys(__qa.gaAll())")
    print('OK persist' if len(k)>=6 and any(x.startswith('gplace:') for x in k) else 'NG persist %s'%k)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
