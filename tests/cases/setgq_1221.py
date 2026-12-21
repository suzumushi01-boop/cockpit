import os,asyncio
# 2026-12-21 総司令：設定の検索で「本番」と入れても出てこなかった（欄が目的地の画面にあった）→ 設定へ移す。目的地の画面からも開ける
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()")
    vis="(id)=>{const e=document.getElementById(id);return !!e&&!!(e.offsetWidth||e.offsetHeight)}"
    for q,ids in [('本番',['gm-pass1']),('Google',['gq-g','gm-pass1']),('検索エンジン',['gq-g'])]:
      await pg.evaluate("(q)=>{document.getElementById('sh-set').hidden=false;const i=document.getElementById('set-q');i.value=q;i.dispatchEvent(new Event('input'))}",q);await pg.wait_for_timeout(150)
      r=[await pg.evaluate(vis,i) for i in ids]
      print(('OK find '+q) if all(r) else 'NG find %s %s'%(q,r))
    await pg.evaluate("document.getElementById('sh-set').hidden=true;document.getElementById('sh-dest').hidden=false;document.getElementById('gq-open').click()");await pg.wait_for_timeout(200)
    r=await pg.evaluate("[document.getElementById('sh-dest').hidden,document.getElementById('sh-set').hidden]")
    v=[await pg.evaluate(vis,i) for i in ['gq-g','gm-pass1']]
    print('OK openFromDest' if r==[True,False] and all(v) else 'NG openFromDest %s %s'%(r,v))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
