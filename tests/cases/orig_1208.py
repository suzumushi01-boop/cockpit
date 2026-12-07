import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-08 総司令：いない場所を出発地にしてルート検索（クルマ・徒歩・電車）／電車モードの節電
R={'code':'Ok','routes':[{'distance':12345,'duration':1500,'geometry':{'type':'LineString','coordinates':[[139.98,35.70],[139.90,35.69],[139.77,35.68]]}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));urls=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'route/v1/driving' in u:urls.append(u);return await r.fulfill(body=json.dumps(R),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    # 出発地を決める → 行き先の「ここへ案内」が「ここまで下見」に
    o=await E("""(()=>{const q=window.__qa;q.origSet({name:'船橋駅',lat:35.70,lon:139.98});return{n:document.getElementById('o-name').textContent,m:!document.getElementById('o-mode').hidden,c:!document.getElementById('o-clr').hidden}})()""")
    print('OK origSet' if o['n']=='船橋駅' and o['m'] and o['c'] else 'NG origSet %s'%o)
    # クルマ：その場所からのルートを描く・距離と時間・声の案内は始めない
    c=await E("""(async()=>{const q=window.__qa;await q.prevRoute({name:'東京駅',lat:35.681,lon:139.767});const p=document.getElementById('prev');return{h:p.hidden,t:p.textContent,lines:document.querySelectorAll('#map path.leaflet-interactive,#map svg path').length}})()""")
    print('OK prevCar' if not c['h'] and '船橋駅 → 東京駅' in c['t'] and '12.3km' in c['t'] and '下見' in c['t'] and urls and '139.98000,35.70000;139.76700,35.68100' in urls[-1] else 'NG prevCar %s %s'%(c,urls[-1:]))
    # 徒歩：歩き用の道を使う
    await E("(()=>{const s=document.getElementById('o-mode');s.value='walk';s.dispatchEvent(new Event('change'))})()")
    w=await E("(async()=>{await window.__qa.prevRoute({name:'東京駅',lat:35.681,lon:139.767});return document.getElementById('prev').textContent})()")
    print('OK prevWalk' if '🚶' in w and 'routed-foot' in urls[-1] else 'NG prevWalk %s %s'%(w,urls[-1:]))
    # 電車：乗換アプリと、電車の経路に入れる
    await E("(()=>{const s=document.getElementById('o-mode');s.value='train';s.dispatchEvent(new Event('change'))})()")
    t=await E("""(async()=>{await window.__qa.prevRoute({name:'東京駅',lat:35.681,lon:139.767});const h=document.getElementById('prev').innerHTML;document.getElementById('prev-tr').click();const r=window.__qa.route();return{h,r:[r.from,r.to]}})()""")
    print('OK prevTrain' if 'transit.yahoo.co.jp/search/result?from=%E8%88%B9%E6%A9%8B&amp;to=%E6%9D%B1%E4%BA%AC' in t['h'] and t['r']==['船橋','東京'] else 'NG prevTrain %s'%t)
    x=await E("(()=>{window.__qa.origClr();return{n:document.getElementById('o-name').textContent,p:document.getElementById('prev').hidden}})()")
    print('OK origClr' if x['n']=='今いる場所' and x['p'] else 'NG origClr %s'%x)
    # 電車の節電：駅が遠い間だけ
    e=await E("""(()=>{const q=window.__qa;document.getElementById('b-train').click();q.setGps(true);q.setSpd(60);
      q.trSet({rels:[],tr:[],near:[],seq:[],at:null,pv:null,nx:{name:'市川',d:5000}});const a=q.trEcoWant();
      q.trSet({rels:[],tr:[],near:[],seq:[],at:null,pv:null,nx:{name:'市川',d:1500}});const b=q.trEcoWant();
      q.setBattLv([[Date.now()-3600e3,0.80],[Date.now(),0.72]]);const bt=q.trBattTxt();q.setGps(false);q.setSpd(0);return{a,b,bt}})()""")
    print('OK trEco' if e['a'] and not e['b'] and '8%/時' in e['bt'] else 'NG trEco %s'%e)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
