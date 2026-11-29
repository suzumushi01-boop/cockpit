import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
STORE={'body':None}
async def dev(p,init,label,act):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'cockpit-nav.json' in u:
        if m=='PUT':STORE['body']=r.request.post_data;STORE['v']=STORE.get('v',0)+1;return await r.fulfill(status=200,body=json.dumps({'eTag':'"v%d"'%STORE['v']}),content_type='application/json')
        if not STORE['body']:return await r.fulfill(status=404,body='{}')
        if 'select=' in u:return await r.fulfill(body=json.dumps({'eTag':'"v%d"'%STORE.get('v',0),'id':'x'}),content_type='application/json')   # 版（eTag）
        return await r.fulfill(body=STORE['body'],content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(init))
    await pg.goto("https://app/?qa=1");await pg.wait_for_timeout(800)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(300)
    out=await pg.evaluate(act);await pg.wait_for_timeout(2500)
    v=await pg.evaluate("document.getElementById('tt-key').value");print(label,'key=',(v[:4]+'…') if v else '(空)',out,'ERR',errs[:2]);await b.close();return v
async def main():
  async with async_playwright() as p:
    # 16 Pro 相当：キーを入れて「送る」
    await dev(p,{'ttKey':'KEY-TEST-1234','keyShare':True},'A',"document.getElementById('key-send').click(),'sent'")
    j=json.loads(STORE['body'] or '{}');print('remote keys', 'tt' in (j.get('keys2') or {}))
    # 11 Pro 相当：共有を承認した端末は、キーなしで開いて同期すると受け取る
    v=await dev(p,{'keyShare':True},'B',"document.getElementById('od-up').click(),'sync'")
    print('OK recv' if v=='KEY-TEST-1234' else 'NG recv')
    # 共有をオフにした端末は受け取らない
    v2=await dev(p,{'keyShare':False},'C',"document.getElementById('od-up').click(),'sync'")
    print('OK optout' if not v2 else 'NG optout')
    # 初期状態（共有の承認なし）では受け取らない（第040号）
    v3=await dev(p,{},'D',"document.getElementById('od-up').click(),'sync'")
    print('OK defaultOff' if not v3 else 'NG defaultOff')
asyncio.run(main())
