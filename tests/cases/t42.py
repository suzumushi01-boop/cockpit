import os,re,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
B=re.search(r"const BUILD='(\d+)'",H).group(1)
H2=H.replace("const BUILD='%s'"%B,"const BUILD='%d'"%(int(B)+1))   # 配備版のほうが新しい場合
# 第040号 第一部の回帰：起動時の自動検査（10項目＋キー保護）・qa/ への共通JSON・正常なら知らせない／異常だけ知らせる・証跡にキーや位置を入れない
TT='SECRETKEY-ABCDEFGH-1234567890';HR='HEREKEY-ZYXWVUTS-0987654321'
S={'qa':[],'newer':False}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    async def page(init,qa=True):
      pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      async def route(r):
        u=r.request.url;m=r.request.method
        if u.startswith('https://app/?qa-build='):return await r.fulfill(body=H2 if S['newer'] else H,content_type='text/html')
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        if '/Apps/CockpitNav/qa/' in u and m=='PUT':S['qa'].append((u,r.request.post_data));return await r.fulfill(status=201,body='{"eTag":"q"}',content_type='application/json')
        if 'cockpit-nav.json' in u:return await r.fulfill(status=200,body='{"eTag":"s"}',content_type='application/json') if m=='PUT' else await r.fulfill(status=404,body='{}')
        return await r.abort()
      await pg.route('**/*',route)
      await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(init))
      await pg.goto('https://app/?qa=1' if qa else 'https://app/');await pg.wait_for_timeout(800)
      return pg,errs
    E=[]
    # 本番（?qa=1 なし）では検査用の窓口がない
    pg,e=await page({},False);E+=e
    print('OK noHookProd' if await pg.evaluate("typeof window.__qa==='undefined'&&typeof window.__odTest==='undefined'") else 'NG noHookProd')
    # サインイン前：OneDrive の異常を知らせ、証跡は端末にためる
    pg,e=await page({'wxLog':False});E+=e
    await pg.evaluate("__qa.setSt({gps:true,lat:35.123456,lon:139.654321,acc:10,spd:0})")
    r=await pg.evaluate("__qa.qaRun('manual')")
    od=[i for i in r['items'] if i['key']=='od'][0]
    w=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('stwarn'))")
    q=await pg.evaluate("JSON.parse(localStorage.getItem('qaQueue')||'[]').length")
    print('OK warnNoSignin' if od['result']=='FAIL' and w and '自動検査' in w and 'OneDrive' in w else 'NG warnNoSignin %s %s'%(od,w))
    print('OK queued' if q==1 and not S['qa'] else 'NG queued %s'%q)
    # サインイン後：ためた分と今回の分を qa/ に保存。正常なら知らせない
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'someone@example.com'}})");await pg.wait_for_timeout(200)
    await pg.evaluate("__qa.setPref({ttKey:'%s',hereKey:'%s',keyShare:true})"%(TT,HR))
    await pg.evaluate("document.getElementById('stwarn').hidden=true")
    r=await pg.evaluate("__qa.qaRun('manual')")
    keys=[i['key'] for i in r['items']];st={i['key']:i['result'] for i in r['items']}
    print('OK items' if keys==['build','gps','od','unsent','wx','gap','dew','tomtom','limit','orig','keys'] and all(v in r['states'] for v in st.values()) else 'NG items %s'%st)
    print('OK flushed' if len(S['qa'])==2 and all('/Apps/CockpitNav/qa/manual/' in u for u,_ in S['qa']) and await pg.evaluate("JSON.parse(localStorage.getItem('qaQueue')||'[]').length")==0 else 'NG flushed %s'%[u for u,_ in S['qa']])
    j=json.loads(S['qa'][-1][1])
    print('OK format' if j.get('app')=='cockpit-nav-qa' and j.get('ver')==1 and j.get('kind')=='manual' and j.get('build')==B and set(j['summary'])==set(j['states']) and j['apiCalls']['live']>=1 and all({'key','name','result','why','mode'}<=set(i) for i in j['items']) else 'NG format')
    print('OK buildPass' if st['build']=='PASS' and st['gps']=='PASS' and st['od']=='PASS' else 'NG buildPass %s'%st)
    w=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('stwarn'))")
    bad=[i for i in r['items'] if i.get('notify')]
    print('OK quiet' if not w and not bad else 'NG quiet %s %s'%(w,bad))
    allq=' '.join(x for _,x in S['qa'])+json.dumps(r,ensure_ascii=False)+await pg.evaluate("document.getElementById('qa-st').textContent")
    leak=[k[i:i+8] for k in (TT,HR) for i in range(len(k)-7) if k[i:i+8] in allq]
    print('OK noKey' if not leak else 'NG noKey %s'%leak[:3])
    print('OK noPos' if '35.12' not in allq and '139.65' not in allq and 'someone@example.com' not in allq else 'NG noPos')
    # 秘密情報の検出と伏せ字
    ok1=await pg.evaluate("__qa.keyLeak('x %s y')"%TT[5:14]);ok2=await pg.evaluate("__qa.keyLeak(__qa.keyRedact('https://a/?key=%s&x=1 Bearer abcdefghijklmnopqrstu'))"%TT)
    ok3=await pg.evaluate("__qa.keyLeak('https://api.tomtom.com/x?key=ZZZZZZZZZZZZ')")
    print('OK leakGuard' if ok1 and not ok2 and ok3 else 'NG leakGuard %s %s %s'%(ok1,ok2,ok3))
    # 新しい版が配備済みなら知らせる（異常のときだけ）
    S['newer']=True
    r=await pg.evaluate("__qa.qaRun('manual')");S['newer']=False
    bi=[i for i in r['items'] if i['key']=='build'][0]
    w=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('stwarn'))")
    nv=await pg.evaluate("(e=>!e.hidden&&e.textContent)(document.getElementById('newver'))")
    # 2026-12-16 総司令：新しい版が出ただけなら赤い異常にせず、緑の「新しいバージョンが使用可能になりました。」
    print('OK warnOnFail' if bi['result']=='FAIL' and not bi['notify'] and not (w and 'BUILDと配備版' in w) and nv and '新しいバージョンが使用可能になりました。' in nv else 'NG warnOnFail %s %s %s'%(bi,w,nv))
    await b.close()
    print('ERR',E[:2])
asyncio.run(main())
