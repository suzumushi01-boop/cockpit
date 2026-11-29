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
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    R=await pg.evaluate("""()=>{const Q=window.__qa,o={};const f=(la,lo,h)=>Q.gpsOk({coords:{latitude:la,longitude:lo,accuracy:5,altitude:20,speed:7,heading:h}});
      // iPhone が向き -1（不明）を返しながら北東へ走る（実機で北向きのまま固まった不具合の回帰）
      for(let i=0;i<6;i++)f(35.70+0.0002*i,140.00+0.0002*i/Math.cos(35.7*Math.PI/180),-1);o.neg=Q.getSt().trk;
      for(let i=0;i<4;i++)f(35.71,140.01,NaN);o.still=Q.getSt().trk;
      f(35.72,140.02,90);o.valid=Q.getSt().trk;return o}""")
    print(json.dumps(R))
    print(('OK ' if 35<=R['neg']<=55 else 'NG ')+'neg');print(('OK ' if R['valid']==90 else 'NG ')+'valid')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
