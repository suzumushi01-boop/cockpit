import os,json,asyncio,math
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-02 総司令の希望：過去の気象を1日ずつ保存し、年月日で呼び出す・文章で残して検索・よく似た日を出す
def mk(days,base):
  h={k:[] for k in['time','temperature_2m','dew_point_2m','relative_humidity_2m','precipitation_probability','precipitation','wind_speed_10m','wind_direction_10m','wind_gusts_10m','cloud_cover','is_day','visibility','pressure_msl','shortwave_radiation']}
  for di,(d,kind) in enumerate(zip(days,base)):
    for hh in range(24):
      h['time'].append(f'{d}T{hh:02d}:00')
      cold=kind=='cold';wet=kind=='rain'
      T=(3 if cold else 12)+6*math.sin((hh-9)/24*2*math.pi);h['temperature_2m'].append(T)
      h['dew_point_2m'].append(T-(0.5 if cold and hh<7 else 4));h['relative_humidity_2m'].append(95 if wet else 70)
      h['precipitation_probability'].append(90 if wet else 10);h['precipitation'].append(2.0 if wet and 8<=hh<=16 else 0)
      h['wind_speed_10m'].append(6 if wet else 2);h['wind_direction_10m'].append(0);h['wind_gusts_10m'].append(16 if wet else 5)
      h['cloud_cover'].append(100 if wet else 10);h['is_day'].append(1 if 6<=hh<=17 else 0);h['visibility'].append(24000)
      h['pressure_msl'].append(1012-hh*0.4 if wet else 1025);h['shortwave_radiation'].append(0 if hh<7 or hh>16 else 300)
  return h
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    OD={}
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u:
        m=r.request.method;path=u.split('/root:')[1] if '/root:' in u else u
        if m=='PUT':OD[path.split(':/content')[0]]=r.request.post_data;return await r.fulfill(status=201,body='{}',content_type='application/json')
        if path.endswith(':/children?$select=name,eTag&$top=999'):return await r.fulfill(body=json.dumps({'value':[{'name':k.split('/')[-1],'eTag':'e1'} for k in OD if k.endswith('.json')]+[{'name':'2025-11-other.json','eTag':'e2'}]}),content_type='application/json')
        if '2025-11-other.json' in path:return await r.fulfill(body=json.dumps({'app':'cockpit-nav-wxd','days':{'2025-11-20':{'t':'2025年11月20日(木) 晴れ。結露 3時間。 【晴れ・結露】','f':[10,2,80,0,5,1020,1,10,3],'src':'era5'}}}),content_type='application/json')
        return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    h=mk(['2025-12-01','2025-12-02','2025-12-03','2026-06-10','2099-01-01'],['cold','rain','cold2','rain','cold'])
    n=await E("h=>__qa.wxdSave(h,'era5',35.6912,139.9876)",h)
    print('OK savePastOnly' if n==4 else 'NG savePastOnly %s'%n)   # 今日以降（2099年）は残さない
    ix=await E("__qa.wxdIdx()")
    t=ix.get('2025-12-02',{}).get('t','')
    ok=all(k in t for k in['2025年12月2日','降水','突風','気圧','【']) and '強風' in t and '雨' in t
    print('OK text' if ok else 'NG text %s'%t)
    c=ix.get('2025-12-01',{}).get('t','')
    print('OK dewText' if '結露' in c and '冷え込み' in c else 'NG dewText %s'%c)
    m=await E("Object.keys(__qa.wxdMoGet('2025-12')||{}).sort()")
    print('OK localStore' if m==['2025-12-01','2025-12-02','2025-12-03'] else 'NG localStore %s'%m)
    la=await E("__qa.wxdMoGet('2025-12')['2025-12-01'].la")
    print('OK placeRounded' if la==35.69 else 'NG placeRounded %s'%la)   # 場所は約1kmに丸める
    s1=await E("__qa.wxdSearch('結露 12月').map(r=>r.d)")
    s2=await E("__qa.wxdSearch('強風').map(r=>r.d)")
    s3=await E("__qa.wxdSearch('2025-12').map(r=>r.d)")
    print('OK search' if '2025-12-01' in s1 and '2025-12-02' not in s1 and s2==['2026-06-10','2025-12-02'] and len(s3)==3 else 'NG search %s %s %s'%(s1,s2,s3))
    sim=await E("(()=>{const f=__qa.wxdIdx()['2025-12-02'].f;return __qa.wxdSimilar(f,'2025-12-02',3).map(r=>[r.d,r.score])})()")
    print('OK similar' if sim and sim[0][0]=='2026-06-10' and sim[0][1]>=90 else 'NG similar %s'%sim)
    # 画面：日誌を開いて年月日で呼び出す → グラフはその日の記録（今の線・予報は出さない）、文章も出す。今に戻る
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(500);await E("document.getElementById('b-wxg')?document.getElementById('b-wxg').click():null");await pg.wait_for_timeout(300)
    await E("document.getElementById('wxg-dia').click()");await pg.wait_for_timeout(200)
    vis=await E("!document.getElementById('wxd').hidden")
    ok=await E("__qa.wxdShow('2025-12-02')");await pg.wait_for_timeout(300)
    v=await E("({sub:document.getElementById('wxg-sub').textContent,txt:document.getElementById('wxd-text').textContent,fc:document.getElementById('wxg-grid').innerHTML.includes('予報 ▶'),cards:document.querySelectorAll('#wxg-grid .wc').length,back:!document.getElementById('wxd-now').hidden})")
    print('OK showDay' if vis and ok and '2025年12月2日' in v['sub'] and '再解析' in v['sub'] and '2025年12月2日' in v['txt'] and not v['fc'] and v['cards']>=4 and v['back'] else 'NG showDay %s %s %s'%(vis,ok,v))
    await E("document.getElementById('wxd-q').value='結露';document.getElementById('wxd-find').click()");await pg.wait_for_timeout(200)
    nb=await E("document.querySelectorAll('#wxd-list button[data-d]').length");await pg.screenshot(path='/tmp/wxd.png')
    print('OK searchUi' if nb>=1 else 'NG searchUi %s'%nb)
    await E("document.getElementById('wxd-now').click()");await pg.wait_for_timeout(300)
    back=await E("document.getElementById('wxd-now').hidden&&!document.getElementById('wxg-sub').textContent.includes('の記録')")
    print('OK backToNow' if back else 'NG backToNow')
    # すでにある日は書き換えない（予報モデルの値で再解析を上書きしない）
    n2=await E("h=>__qa.wxdSave(h,'fc',35.69,139.98)",h)
    print('OK noOverwrite' if n2==0 else 'NG noOverwrite %s'%n2)
    # OneDrive：月ごと・端末ごとの .json と、文章だけの .txt を送る。もう1台の分も読み込んで検索の対象にする
    await E("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await E("__qa.wxdPush()");await pg.wait_for_timeout(800)
    ks=sorted(OD.keys());js=[k for k in ks if k.endswith('.json') and '/wx/diary/2025-12-' in k];tx=[k for k in ks if k.endswith('.txt') and '/wx/diary/2025-12-' in k]
    ok=bool(js and tx) and len(json.loads(OD[js[0]])['days'])==3 and '2025年12月2日' in OD[tx[0]]
    print('OK oneDrive' if ok else 'NG oneDrive %s'%ks)
    await E("__qa.wxdPull()");await pg.wait_for_timeout(800)
    print('OK pullOther' if '2025-11-20' in await E("__qa.wxdSearch('結露').map(r=>r.d)") else 'NG pullOther')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
