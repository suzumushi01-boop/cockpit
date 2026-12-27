import os,asyncio
# 2026-12-27 総司令「この先の先を『せん』と読む」「反対側が車線が減るのをアナウンス（1.5→1）」「信号のない横断歩道を簡単に登録したい」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    y=await E("[__qa.yomiFix('この先約100メートル、車線が減ります'),__qa.yomiFix('クルマで1分先のファミリーマート'),__qa.yomiFix('優先道路です'),__qa.yomiFix('300メートル先、左です')]")
    print('OK yomiSaki' if y==['このさき約100メートル、車線が減ります','クルマで1分さきのファミリーマート','優先道路です','300メートルさき、左です'] else 'NG yomiSaki %s'%y)
    L=await E("""(()=>{const f=__qa.riLanes;return[f({lanes:'3'},true),f({lanes:'3','lanes:forward':'2','lanes:backward':'1'},true),f({lanes:'3','lanes:forward':'2','lanes:backward':'1'},false),f({lanes:'3','lanes:forward':'2'},false),f({lanes:'4'},false),f({lanes:'2',oneway:'yes'},false)]})()""")
    L=[None if v is None or v!=v else v for v in L]
    print("OK laneDir" if L==[None,2,1,1,2,2] else 'NG laneDir %s'%L)
    for i in range(6):
      await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70+%f,longitude:139.98,accuracy:5,altitude:5,speed:10,heading:0}})"%(i*0.0001))
      await pg.wait_for_timeout(1000)
    x=await E("(()=>{__qa.stQ.gps=true;const n0=__qa.xwuQ().length;__qa.xwQuick();const L=__qa.xwuQ(),u=L[L.length-1];return{n:L.length-n0,lat:u&&u.lat,undo:!document.getElementById('undo').hidden}})()")
    await E("document.getElementById('undo-b').click()");n2=await E("__qa.xwuQ().length")
    v=await E("(()=>{const s=__qa.stQ;s.gps=true;s.spd=40;document.getElementById('b-rmenu').click();return !!document.querySelector('#rmenu .rdrv [data-rm=xw]')})()")
    print('OK xwQuick' if x['n']==1 and x['lat'] and x['lat']<35.7005 and x['undo'] and n2==0 and v else 'NG xwQuick %s %s %s'%(x,n2,v))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
