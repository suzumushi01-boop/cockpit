import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 回帰：iPhone は止まっていると速度を -1（分からない）で返すことがあり、速度が前の値のまま残って「Stopped」が言えなかった
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    T=[1764500000000]
    async def fix(lat,spd):
      T[0]+=2000;await pg.evaluate("__qa.gpsOk({timestamp:%d,coords:{latitude:%f,longitude:139.76,accuracy:8,altitude:20,speed:%s,heading:-1}})"%(T[0],lat,spd))
    sp=lambda:pg.evaluate("__qa.getSt().spd")
    await fix(35.680,8.3);await fix(35.6802,8.3);a=await sp()       # 時速30kmで走行
    await fix(35.68020,-1);await fix(35.680201,-1);b2=await sp()      # 速度 -1 のまま、ほとんど動かない
    print('OK zeroWhenStill' if a>25 and b2==0 else 'NG zeroWhenStill %s %s'%(a,b2))
    await fix(35.6803,-1);c=await sp()                                # 速度 -1 だが約11m動いた（2秒で）
    print('OK fromMove' if 15<c<30 else 'NG fromMove %s'%c)
    await fix(35.6803,0.0);d=await sp();print('OK useReported' if d==0 else 'NG useReported %s'%d)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
