import os,asyncio
# 2027-01-01 総司令「ナビ誘導の際に道幅の広い道を選ぶのを足そう」：設定に「道幅の広い道を優先」・候補から国道などの割合が高く曲がりの少ない道を選ぶ・遅すぎる道は選ばない
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    st=lambda n,r,d,t='continue':"{distance:%d,name:'%s',ref:'%s',maneuver:{type:'%s'}}"%(d,n,r,t)
    js="""(()=>{const A={id:'A',duration:600,distance:7000,legs:[{steps:[%s,%s,%s,%s,%s]}]};const B={id:'B',duration:660,distance:8000,legs:[{steps:[%s,%s]}]};const C={id:'C',duration:1000,distance:9000,legs:[{steps:[%s]}]};
      return [__qa.widePickQ([A,B]).id,__qa.widePickQ([A,C]).id,!!document.querySelector('[data-rc=rcWide]')]})()"""%(st('','',1500,'turn'),st('','',1500,'turn'),st('','',1500,'turn'),st('','',1500,'turn'),st('','',1000,'turn'),st('','国道14号',7500),st('','',500,'turn'),st('','国道16号',9000))
    r=await E(js)
    print('OK widePick' if r[0]=='B' else 'NG widePick %s'%r)
    print('OK notSlow' if r[1]=='A' else 'NG notSlow %s'%r)
    print('OK chk' if r[2] else 'NG chk')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
