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
        if m=='PUT':STORE['body']=r.request.post_data;return await r.fulfill(status=200,body='{}',content_type='application/json')
        return await r.fulfill(body=STORE['body'],content_type='application/json') if STORE['body'] else await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(init))
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await pg.wait_for_timeout(300)
    out=await pg.evaluate(act);await pg.wait_for_timeout(2500)
    v=await pg.evaluate("document.getElementById('tt-key').value");print(label,'key=',(v[:4]+'…') if v else '(空)',out,'ERR',errs[:2]);await b.close();return v
async def main():
  async with async_playwright() as p:
    # 16 Pro 相当：キーを入れて「送る」
    await dev(p,{'ttKey':'KEY-TEST-1234'},'A',"document.getElementById('key-send').click(),'sent'")
    j=json.loads(STORE['body'] or '{}');print('remote keys', 'tt' in (j.get('keys') or {}))
    # 11 Pro 相当：キーなしで開いて同期すると受け取る
    v=await dev(p,{},'B',"document.getElementById('od-up').click(),'sync'")
    print('OK recv' if v=='KEY-TEST-1234' else 'NG recv')
    # 共有をオフにした端末は受け取らない
    v2=await dev(p,{'keyShare':False},'C',"document.getElementById('od-up').click(),'sync'")
    print('OK optout' if not v2 else 'NG optout')
asyncio.run(main())
