import os,asyncio
# 2026-12-31 総司令「気象の記録がiPhoneに保存できません、が何回も出る」：答え合わせの予報が場所を取りすぎない・足りない時は減らして気象の記録を入れる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    r=await E("""(()=>{const S=__qa.fcvSQ();for(const k of Object.keys(S))delete S[k];const arr=new Array(400).fill(12.3);for(let i=0;i<400;i++)S[String(1700000000+i*3600)+'|35.6|139.9']={t0:1,pr:arr,pp:arr,ws:arr,wg:arr,cc:arr};__qa.fcvSaveQ();const a=(localStorage.getItem('fcvSnap')||'').length;
      /* 残りをほぼ埋める */let n=0;const big='x'.repeat(200000);try{for(;n<200;n++)localStorage.setItem('junk'+n,big)}catch(e){}
      const before=(localStorage.getItem('fcvSnap')||'').length;const fr=__qa.storeRelief();const after=(localStorage.getItem('fcvSnap')||'').length;for(let i=0;i<n;i++)localStorage.removeItem('junk'+i);return[a<=500000,fr>0,after<before]})()""")
    print('OK fcvCap' if r==[True,True,True] else 'NG fcvCap %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
