import os,asyncio
# 2026-12-25 総司令のスクショ：Web のゲスト版で毎回「自動検査：OneDriveの認証状態に異常があります」と出ていた（ゲストは OneDrive を使わないので、見送りにする）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    out={}
    for mode,url in [('guest','https://app/?guest=1&qa=1'),('owner','https://app/?qa=1')]:
      ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[]
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto(url);await pg.wait_for_timeout(1200)
      out[mode]=await pg.evaluate("__qa.qaCheck().then(R=>{const I=R.items||R;const x=(Array.isArray(I)?I:Object.values(I)).find(i=>i.key==='od');return x?[x.result,x.why]:null})")
      await ctx.close()
    g,o=out['guest'],out['owner']
    print('OK guestSkip' if g and g[0]=='SKIP' and 'ゲスト' in g[1] else 'NG guestSkip %s'%g)
    print('OK ownerCheck' if o and o[0]!='SKIP' or (o and '未設定' in o[1]) else 'NG ownerCheck %s'%o)
    print('ERR []');await b.close()
asyncio.run(main())
