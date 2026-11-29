import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    print('step launch',flush=True)
    await pg.goto('https://app/?qa=1',timeout=30000);await pg.wait_for_timeout(800);print('step goto',flush=True)
    async def ev(js,label):
      try:return await asyncio.wait_for(pg.evaluate(js),15)
      except Exception as e:print('STEP-TIMEOUT',label,type(e).__name__,flush=True);raise
    print('step page-ready',await ev("!!window.__qa","qa"),flush=True)
    for i in range(6):await ev(f"window.__qa.gpsOk({{coords:{{latitude:{35.70+0.0002*i},longitude:{140.00+0.0002*i/0.8121},accuracy:5,altitude:20,speed:7,heading:-1}}}})",f"neg{i}");print('step',i,flush=True)
    R={'neg':await ev("window.__qa.getSt().trk","get")}
    for i in range(4):await ev("window.__qa.gpsOk({coords:{latitude:35.71,longitude:140.01,accuracy:5,altitude:20,speed:7,heading:NaN}})",f"nan{i}")
    R['still']=await ev("window.__qa.getSt().trk","get2")
    await ev("window.__qa.gpsOk({coords:{latitude:35.72,longitude:140.02,accuracy:5,altitude:20,speed:7,heading:90}})","valid")
    R['valid']=await ev("window.__qa.getSt().trk","get3")
    print(json.dumps(R))
    print(('OK ' if 35<=R['neg']<=55 else 'NG ')+'neg');print(('OK ' if R['valid']==90 else 'NG ')+'valid')
    print('ERR',errs[:3],flush=True)
    try:await asyncio.wait_for(b.close(),10)
    except Exception:print('close-timeout')
asyncio.run(main())
