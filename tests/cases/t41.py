import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 第040号 第二部・第三部の回帰：同期失敗で「送りました」と出さない／複数端末の同時更新（eTag）／キーごとの更新日時／共有停止とOneDrive上のキーの削除の区別
# OneDrive の模擬：cockpit-nav.json を版（eTag）付きで持つ。キーはすべて架空
S={'body':None,'v':0,'fail':False,'inject':None,'puts':[],'c412':0}
def et():return '"v%d"'%S['v']
async def od(r):
  u=r.request.url;m=r.request.method
  if m=='PUT':
    if S['fail']:S['puts'].append(500);return await r.fulfill(status=500,body='{}')
    if S['inject']:f=S['inject'];S['inject']=None;f()   # ほかの端末が先に書いた
    im=r.request.headers.get('if-match')
    if im and im!=et():S['c412']+=1;S['puts'].append(412);return await r.fulfill(status=412,body='{}')
    if not im and S['body'] and 'conflictBehavior=fail' in u:S['puts'].append(409);return await r.fulfill(status=409,body='{}')
    S['body']=r.request.post_data;S['v']+=1;S['puts'].append(200);return await r.fulfill(status=200,body=json.dumps({'eTag':et()}),content_type='application/json')
  if not S['body']:return await r.fulfill(status=404,body='{}')
  if 'select=' in u:return await r.fulfill(body=json.dumps({'eTag':et(),'id':'x'}),content_type='application/json')
  return await r.fulfill(body=S['body'],content_type='application/json')
def setb(d):S['body']=json.dumps(d,ensure_ascii=False);S['v']+=1
def body():return json.loads(S['body'] or '{}')
async def dev(p,init):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'cockpit-nav.json' in u:return await od(r)
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify(%s))}"%json.dumps(init))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(200)
    return b,pg,errs
P="JSON.parse(localStorage.getItem('cockpitnav'))"
async def main():
  async with async_playwright() as p:
    E=[]
    # 1. 同期に失敗したときは「送りました」と出さない。処理中に呼ばれても結果を返す
    b,pg,e=await dev(p,{'keyShare':True,'ttKey':'TT-FAIL-0001','ttKeyAt':100});E+=e
    S['fail']=True
    await pg.evaluate("document.getElementById('key-send').click()");await pg.wait_for_timeout(2500)
    t=await pg.evaluate("document.getElementById('tr-out').textContent")
    print('OK failMsg' if '送れませんでした' in t and '送りました' not in t else 'NG failMsg '+t)
    r=await pg.evaluate("Promise.all([__qa.odSync(true),__qa.odSync(true)])")
    print('OK busyResult' if all(x and x.get('ok') is False for x in r) else 'NG busyResult %s'%r)
    await b.close();S['fail']=False;S['body']=None;S['puts']=[]
    # 2. 同時更新：Aが読んでから書くまでに別の端末が書いた → 412 で止まり、読み直して両方を残す。キーは種類ごとに新しいほう
    setb({'app':'cockpit-nav','ver':3,'exported':'2026-11-01T00:00:00Z','tomb':{},'favs':[{'id':1,'name':'B地点','lat':35.0,'lon':139.0,'cat':0}],
          'keys2':{'v':2,'here':{'k':'HERE-NEW-B','at':2000}},'keys':{'tt':'LEGACY-TT-0001','here':'','at':500}})
    def other():
      d=body();d['favs'].append({'id':2,'name':'C地点','lat':35.1,'lon':139.1,'cat':0});d['keys2']['tt']={'k':'TT-OLD-C','at':2500};setb(d)
    S['inject']=other
    b,pg,e=await dev(p,{'keyShare':True,'ttKey':'TT-NEW-A','ttKeyAt':3000,'hereKey':'HERE-OLD-A','hereKeyAt':1000});E+=e
    r=await pg.evaluate("__qa.odSync(true)");await pg.wait_for_timeout(300)
    d=body();ids=sorted(f['id'] for f in d.get('favs',[]));K=d.get('keys2',{})
    print('OK etag412' if S['c412']>=1 and S['puts'][:2]==[412,200] and r.get('ok') else 'NG etag412 %s %s'%(S['puts'],r))
    print('OK merged' if ids==[1,2] else 'NG merged %s'%ids)
    print('OK perKey' if K.get('tt',{}).get('k')=='TT-NEW-A' and K.get('here',{}).get('k')=='HERE-NEW-B' else 'NG perKey %s'%K)
    L=await pg.evaluate(P)
    print('OK recvNewer' if L.get('hereKey')=='HERE-NEW-B' and L.get('ttKey')=='TT-NEW-A' else 'NG recvNewer')
    # 3. 共有をやめる：受け取らない・OneDrive上のキーは消さない
    await pg.evaluate("const c=document.getElementById('key-share');c.checked=false;c.dispatchEvent(new Event('change'))")
    d=body();d['keys2']['tt']={'k':'TT-NEWER-B','at':9000};setb(d)
    r=await pg.evaluate("__qa.odSync(true)");await pg.wait_for_timeout(300)
    L=await pg.evaluate(P);d=body()
    print('OK stopNoRecv' if L.get('ttKey')=='TT-NEW-A' else 'NG stopNoRecv')
    print('OK stopKeepsCloud' if d.get('keys2',{}).get('tt',{}).get('k')=='TT-NEWER-B' and d.get('keys2',{}).get('here',{}).get('k')=='HERE-NEW-B' and 'keys' in d else 'NG stopKeepsCloud %s'%d.get('keys2'))
    # OneDrive上のキーの削除：削除の印だけ残し、旧形式も消す。この端末のキーと共有の設定はそのまま
    await pg.evaluate("document.getElementById('key-del').click()");await pg.wait_for_timeout(2500)
    L=await pg.evaluate(P);d=body();K=d.get('keys2',{})
    print('OK cloudDel' if all(K.get(n,{}).get('del') and not K.get(n,{}).get('k') for n in ('tt','here')) and 'keys' not in d else 'NG cloudDel %s'%d)
    print('OK localKept' if L.get('ttKey')=='TT-NEW-A' and L.get('hereKey')=='HERE-NEW-B' and L.get('keyShare') is False else 'NG localKept')
    await b.close()
    # 共有オンの別の端末が古いキーを持っていても、削除したキーを戻さない
    b,pg,e=await dev(p,{'keyShare':True,'ttKey':'TT-OLD-D','ttKeyAt':5000});E+=e
    await pg.evaluate("__qa.odSync(true)");await pg.wait_for_timeout(300)
    d=body();L=await pg.evaluate(P)
    print('OK noResurrect' if d['keys2']['tt'].get('del') and 'TT-OLD-D' not in S['body'] and L.get('ttKey')=='TT-OLD-D' else 'NG noResurrect %s'%d.get('keys2'))
    await b.close()
    print('ERR',E[:2])
asyncio.run(main())
