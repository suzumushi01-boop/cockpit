# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-21 総司令「任意の別端末で実験できるようゲスト版も。本番にはパスワードを入れないと入れない。ゲスト版はたなのデータとは全く無関係。
#   OneDrive ①使わない ②別アカウントで別管理。検索 ①Google は使わない ②別アカウントで別管理。本番の機能の更新はゲスト版にも」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TOK='a'*64
async def mk(p,seed,url):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  st={'gplace':0,'own':0,'ownKey':[],'nom':0,'hdr':[],'auth':[]}
  async def route(r):
    u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    if '/auth' in u:
      d=json.loads(r.request.post_data or '{}');st['auth'].append(len(d.get('p','')))
      if d.get('p')=='neko':return await r.fulfill(body=json.dumps({'token':TOK}),content_type='application/json',headers=h)
      return await r.fulfill(status=401,body='{"error":"wrong"}',content_type='application/json',headers=h)
    if '/gquota' in u:
      ok=(r.request.headers.get('x-cn-token')==TOK)
      return await r.fulfill(body=json.dumps({'used':999,'limit':1000,'month':'2000-01','needAuth':not ok}),content_type='application/json',headers=h)
    if '/gplace' in u:
      st['gplace']+=1;st['hdr'].append(r.request.headers.get('x-cn-token'))
      if r.request.headers.get('x-cn-token')!=TOK:return await r.fulfill(status=401,body='{"error":"auth"}',content_type='application/json',headers=h)
      return await r.fulfill(body=json.dumps({'places':[{'name':'本番G店','addr':'千葉県','lat':35.71,'lon':139.99}],'used':1,'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
    if 'places.googleapis.com' in u:
      st['own']+=1;st['ownKey'].append(r.request.headers.get('x-goog-api-key'))
      return await r.fulfill(body=json.dumps({'places':[{'displayName':{'text':'自分キー店'},'formattedAddress':'東京都','location':{'latitude':35.7,'longitude':139.9}}]}),content_type='application/json',headers=h)
    if 'nominatim' in u:st['nom']+=1;return await r.fulfill(body='[{"name":"無料の結果","display_name":"無料の結果, 船橋市","lat":"35.70","lon":"139.98"}]',content_type='application/json',headers=h)
    if 'msearch.gsi' in u:return await r.fulfill(body='[]',content_type='application/json',headers=h)
    return await r.abort()
  await pg.route('**/*',route)
  await pg.add_init_script("if(!sessionStorage.getItem('guest:i')&&!sessionStorage.getItem('i')){const S=%s;for(const k in S)Storage.prototype.setItem.call(localStorage,k,S[k]);sessionStorage.setItem('i',1);sessionStorage.setItem('guest:i',1)}"%json.dumps(seed))
  await pg.goto(url);await pg.wait_for_timeout(900)
  await pg.evaluate("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(200)
  return b,pg,st,errs
RAWKEYS="(()=>{const o={};const g=Object.getOwnPropertyDescriptor(Storage.prototype,'getItem');for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);o[k]=1}return Object.keys(o).sort()})()"
async def main():
  async with async_playwright() as p:
    E=[]
    # 1 初めての端末はゲストで始まり、保存は guest: 付きだけ
    b,pg,st,e=await mk(p,{},'https://app/');E+=e
    r=await pg.evaluate("[window.CN_GUEST,document.getElementById('t-guest').hidden]")
    await pg.evaluate("localStorage.setItem('cockpitnav-favs','[]')")
    k=await pg.evaluate(RAWKEYS)
    print('OK newGuest' if r==[True,False] and 'cnMode' in k and all(x=='cnMode' or x.startswith('guest:') for x in k) else 'NG newGuest %s %s'%(r,k))
    await b.close()
    # 2 前から使っている端末は本番のまま
    b,pg,st,e=await mk(p,{'cockpitnav':json.dumps({'acDR':46})},'https://app/');E+=e
    r=await pg.evaluate("[window.CN_GUEST,localStorage.getItem('cnMode'),document.getElementById('t-guest').hidden]")
    print('OK oldOwner' if r==[False,'owner',True] else 'NG oldOwner %s'%r)
    await b.close()
    # 3 ゲストは本番のデータを読まない・書き換えない
    seed={'cnMode':'guest','cockpitnav':json.dumps({'acDR':46,'ttKey':'TT-SECRET','base':'夜'}),'cockpitnav-favs':json.dumps([{'name':'本番の家','lat':35,'lon':139}])}
    b,pg,st,e=await mk(p,seed,'https://app/?qa=1');E+=e
    r=await pg.evaluate("[window.CN_GUEST,localStorage.getItem('cockpitnav-favs'),(JSON.parse(localStorage.getItem('cockpitnav')||'{}')).ttKey||null]")
    raw=await pg.evaluate("[cnRaw.get('cockpitnav'),cnRaw.get('guest:cockpitnav')||'']")
    print('OK isolate' if r[0] is True and (r[1] in (None,'[]')) and r[2] is None and json.loads(raw[0]).get('ttKey')=='TT-SECRET' and json.loads(raw[0]).get('acDR')==46 and 'TT-SECRET' not in raw[1] else 'NG isolate %s %s'%(r,raw))
    # ゲスト①：Google は使わない・OneDrive の欄は出ない
    res=await pg.evaluate("__qa.searchPlace('オートバックス').then(R=>R.map(x=>x.name))")
    od=await pg.evaluate("[...document.querySelectorAll('[data-odsec]')].length>0&&[...document.querySelectorAll('[data-odsec]')].every(x=>x.hidden)")
    print('OK guestFree' if res and res[0]=='無料の結果' and st['gplace']==0 and st['own']==0 and od else 'NG guestFree %s %s %s'%(res,st,od))
    # ゲスト②：自分のキー・上限2回で止まる・中継には行かない
    await pg.evaluate("""(()=>{const c=id=>{const e=document.getElementById(id);e.checked=true;e.dispatchEvent(new Event('change'))};c('gm-gs1');c('gm-od1');
      const k=document.getElementById('gm-key');k.value='MY-OWN-KEY';k.dispatchEvent(new Event('change'));const l=document.getElementById('gm-lim');l.value='2';l.dispatchEvent(new Event('change'))})()""")
    await pg.wait_for_timeout(200)
    a=await pg.evaluate("__qa.searchPlace('a').then(R=>R[0].name)");b2=await pg.evaluate("__qa.searchPlace('b').then(R=>R[0].name)");c=await pg.evaluate("__qa.searchPlace('c').then(R=>R[0].name)")
    chip=await pg.evaluate("document.getElementById('t-gqn').textContent")
    odv=await pg.evaluate("[...document.querySelectorAll('[data-odsec]')].every(x=>!x.hidden)")
    rawk=await pg.evaluate("cnRaw.get('cockpitnav')")
    print('OK guestOwn' if [a,b2,c]==['自分キー店','自分キー店','無料の結果'] and st['own']==2 and set(st['ownKey'])=={'MY-OWN-KEY'} and st['gplace']==0 and chip=='0' and odv and 'MY-OWN-KEY' not in rawk else 'NG guestOwn %s %s %s %s'%([a,b2,c],st,chip,odv))
    # ゲストから本番へ：違うパスワード → 入れない。合う → 本番
    await pg.evaluate("document.getElementById('gm-pass2').value='bad';document.getElementById('gm-auth2').click()");await pg.wait_for_timeout(300)
    t=await pg.evaluate("[document.getElementById('gm-st').textContent,cnRaw.get('cnMode'),document.getElementById('gm-pass2').value]")
    toast=await pg.evaluate("[document.body.innerText.includes('⚠ パスワードが違います'),document.getElementById('gm-auth2').textContent,document.getElementById('gm-auth2').disabled]")
    print('OK wrongPass' if 'パスワードが違います' in t[0] and t[1]=='guest' and t[2]=='' and toast==[True,'本番に入る',False] else 'NG wrongPass %s %s'%(t,toast))
    # 2026-12-22 総司令「入れても無反応」：キーボードの改行（開く）でも送る
    await pg.evaluate("(()=>{const i=document.getElementById('gm-pass2');i.value='neko';i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))})()");await pg.wait_for_timeout(1800)
    r=await pg.evaluate("[window.CN_GUEST,localStorage.getItem('cnMode'),localStorage.getItem('cnTok'),JSON.parse(localStorage.getItem('cockpitnav')).ttKey]")
    print('OK toOwner' if r==[False,'owner',TOK,'TT-SECRET'] else 'NG toOwner %s'%r)
    await b.close()
    # 4 本番：パスワード前は Google を使わない（無料）。月が替わった表示は0回から。パスワード後は Google
    b,pg,st,e=await mk(p,{'cnMode':'owner','cockpitnav':json.dumps({'acDR':46})},'https://app/?qa=1');E+=e
    await pg.evaluate("__qa.gqFetch()");await pg.wait_for_timeout(200)
    r=await pg.evaluate("[document.getElementById('t-gq').hidden,document.getElementById('gq-st').textContent]")
    res=await pg.evaluate("__qa.searchPlace('x').then(R=>R[0].name)")
    print('OK ownerNeedPass' if r[0] is True and 'パスワード' in r[1] and res=='無料の結果' and st['gplace']==0 else 'NG ownerNeedPass %s %s %s'%(r,res,st))
    await pg.evaluate("document.getElementById('gm-pass1').value='neko';document.getElementById('gm-auth1').click()");await pg.wait_for_timeout(600)
    r=await pg.evaluate("[document.getElementById('t-gq').hidden,document.getElementById('t-gqn').textContent,localStorage.getItem('cnTok')]")
    res=await pg.evaluate("__qa.searchPlace('x').then(R=>R[0].name)")
    print('OK ownerGoogle' if r==[False,'1000',TOK] and res=='本番G店' and st['hdr'][-1]==TOK else 'NG ownerGoogle %s %s %s'%(r,res,st))
    # 本番 → ゲストへ（2回押す）
    await pg.evaluate("document.getElementById('gm-toguest').click()");m1=await pg.evaluate("localStorage.getItem('cnMode')")
    await pg.evaluate("document.getElementById('gm-toguest').click()");await pg.wait_for_timeout(1800)
    r=await pg.evaluate("[window.CN_GUEST,cnRaw.get('cnMode'),cnRaw.get('cnTok')]")
    print('OK toGuest' if m1=='owner' and r==[True,'guest',None] else 'NG toGuest %s %s'%(m1,r))
    await b.close()
    print('ERR',E[:3])
asyncio.run(main())
