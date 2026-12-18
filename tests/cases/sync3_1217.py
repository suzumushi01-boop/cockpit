import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-16 総司令「どの端末の設定・データも3台みんなで差分追加同期。設定はパターンから各自の端末で取り込む」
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
async def main():
  async with async_playwright() as p:
    E=[]
    # A（黒）：パターン①を覚え、歩き道を1本持って同期
    b,pg,e=await dev(p,{'devSlot':'ip11k','devId':'ip11k','devName':'iPhone11Pro黒','acDR':120,'ttKey':'TT-SECRET-0001','ttKeyAt':5});E+=e
    await pg.evaluate("localStorage.setItem('walks',JSON.stringify([{id:111,name:'駅まで',pts:[[35.69,139.98],[35.70,139.99]],marks:[],steps:10}]))")
    await pg.reload();await pg.wait_for_timeout(800);await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(200)
    await pg.evaluate("document.getElementById('b-pat').click()");await pg.wait_for_timeout(200)
    await pg.fill('[data-pn=\"0\"]','通勤');await pg.evaluate("document.querySelector('[data-psave=\"0\"]').click()")
    r=await pg.evaluate("__qa.odSync(true)");await b.close()
    d=body();me=list((d.get('devs') or {}).values())
    print('OK upA' if r.get('ok') and d.get('pats') and d['pats'][0]['name']=='通勤' and [w['id'] for w in d.get('walks',[])]==[111] and me and me[0]['name']=='iPhone11Pro黒' else 'NG upA %s %s'%(r,json.dumps(d)[:300]))
    print('OK noKeyInDevs' if 'TT-SECRET' not in json.dumps(d.get('devs')) and 'TT-SECRET' not in json.dumps(d.get('pats')) else 'NG noKeyInDevs')
    # B（赤）：まっさらな端末で同期 → ①・歩き道・Aの設定が届く。自分の設定は自動では変わらない
    b,pg,e=await dev(p,{'devSlot':'ip11r','devId':'ip11r','devName':'iPhone11Pro赤','acDR':46});E+=e
    r=await pg.evaluate("__qa.odSync(true)")
    x=await pg.evaluate("[JSON.parse(localStorage.getItem('cockpitnav-pat')||'[]').map(p=>p&&p.name).join(','),JSON.parse(localStorage.getItem('walks')||'[]').map(w=>w.id).join(','),JSON.parse(localStorage.getItem('cockpitnav')).acDR]")
    await pg.evaluate("document.getElementById('b-pat').click()");await pg.wait_for_timeout(200)
    L=await pg.evaluate("document.getElementById('pat-dev').textContent")
    print('OK downB' if x[0]=='通勤' and x[1]=='111' and x[2]==46 and 'iPhone11Pro黒' in L else 'NG downB %s %s'%(x,L[:120]))
    # Bでパターン②を覚えて同期 → Aでも①②がそろう
    await pg.fill('[data-pn=\"1\"]','ドライブ');await pg.evaluate("document.querySelector('[data-psave=\"1\"]').click()")
    await pg.evaluate("__qa.odSync(true)")
    # Aの設定を取り込む（2回押し）→ 再読み込み後に acDR=120
    await pg.evaluate("document.querySelector('[data-dload=ip11k][data-dcat=all]').click()");await pg.evaluate("document.querySelector('[data-dload=ip11k][data-dcat=all]').click()");await pg.wait_for_timeout(1500)
    v=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).acDR")
    n=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).devName")
    print('OK importDev' if v==120 and n=='iPhone11Pro赤' else 'NG importDev %s %s'%(v,n))
    await b.close()
    d=body();print('OK bothPats' if [q and q['name'] for q in d['pats']][:2]==['通勤','ドライブ'] and len(d.get('devs',{}))==2 else 'NG bothPats %s'%json.dumps(d.get('pats'))[:200])
    print('ERR',E[:3])
asyncio.run(main())
