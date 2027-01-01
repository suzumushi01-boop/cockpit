# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-21 総司令「Google にする。エンタープライズ。無料枠を上限に。残り回数を一番上に表示（オンオフ）」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def run(p,nokey):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  st={'used':10,'nom':0,'g':0}
  async def route(r):
    u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    if '/gquota' in u:
      if nokey:return await r.fulfill(status=503,body=json.dumps({'error':'nokey','limit':1000,'used':0}),content_type='application/json',headers=h)
      return await r.fulfill(body=json.dumps({'used':st['used'],'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
    if '/gplace' in u:
      st['g']+=1
      if nokey:return await r.fulfill(status=503,body=json.dumps({'error':'nokey'}),content_type='application/json',headers=h)
      st['used']+=1
      if st['used']>1000:return await r.fulfill(status=429,body=json.dumps({'error':'limit','used':1000,'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      return await r.fulfill(body=json.dumps({'places':[{'name':'オートバックス テスト店','addr':'日本、〒273-0000 千葉県船橋市1-1','lat':35.71,'lon':139.99,'tel':'047-000-0000','open':True}],'used':st['used'],'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
    if 'nominatim' in u:st['nom']+=1;return await r.fulfill(body='[{"name":"無料の結果","display_name":"無料の結果, 船橋市","lat":"35.70","lon":"139.98"}]',content_type='application/json',headers=h)
    if 'msearch.gsi' in u:return await r.fulfill(body='[]',content_type='application/json',headers=h)
    return await r.abort()
  await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
  E=pg.evaluate
  await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
  await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
  await E("__qa.gqFetch()");await pg.wait_for_timeout(200)
  out={}
  out['chip']=await E("[document.getElementById('t-gq').hidden,document.getElementById('t-gqn').textContent]")
  out['res']=await E("__qa.searchPlace('オートバックス').then(R=>R.map(x=>x.name+'|'+x.addr))")
  out['chip2']=await E("document.getElementById('t-gqn').textContent")
  out['st']=dict(st)
  await E("(()=>{const c=document.getElementById('gq-show');c.checked=false;c.dispatchEvent(new Event('change'))})()")
  out['hide']=await E("document.getElementById('t-gq').hidden")
  await E("(()=>{const c=document.getElementById('gq-f');c.checked=true;c.dispatchEvent(new Event('change'))})()")
  out['radio']=await E("[document.getElementById('gq-g').checked,document.getElementById('gq-f').checked]")
  g0=st['g'];await E("__qa.searchPlace('テスト')");out['offUsesFree']=st['g']==g0
  await E("window.__qa.vSetCmd&&__qa.vSetCmd('検索をグーグルにして')");out['voiceG']=await E("document.getElementById('gq-g').checked")
  out['errs']=errs[:3];await b.close();return out
async def main():
  async with async_playwright() as p:
    o=await run(p,False)
    ok=o['chip']==[False,'990'] and o['res'] and o['res'][0].startswith('オートバックス テスト店|千葉県船橋市1-1・☎ 047-000-0000・営業中') and o['chip2']=='989' and o['st']['nom']==0 and o['hide'] and o['offUsesFree'] and o['radio']==[False,True] and o['voiceG']
    print('OK google' if ok else 'NG google %s'%o)
    n=await run(p,True)
    ok2=n['chip'][0] is True and n['res'] and n['res'][0].startswith('無料の結果')
    print('OK noKeyFree' if ok2 else 'NG noKeyFree %s'%n)
    print('ERR',(o['errs']+n['errs'])[:3])
asyncio.run(main())
