import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 回帰：航跡を隠してからもう一度出すと消えていた（2026-11-30 総司令の報告）。隠しても線は残して記録を続け、走行の記録も止めない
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
    async def drive(n,lat0):
      for i in range(n):
        await pg.evaluate("window.__qa.gpsOk({coords:{latitude:%f,longitude:139.76,accuracy:5,altitude:20,speed:8,heading:0}})"%(lat0+0.0003*i));await pg.wait_for_timeout(60)
    S=lambda:pg.evaluate("window.__qa.getSt()")
    await drive(6,35.680);a=await S()
    await pg.evaluate("document.getElementById('b-rec').click()");h=await S()
    await drive(5,35.682);h2=await S()
    await pg.evaluate("document.getElementById('b-rec').click()");s=await S()
    print('OK drawn' if min(a['trkN'])>=5 and all(a['trkOn']) else 'NG drawn %s'%a)
    print('OK hidden' if not any(h['trkOn']) and h['trkN']==a['trkN'] and not h['trkShow'] else 'NG hidden %s'%h)
    print('OK keepsRecording' if h2['rec'] and min(h2['trkN'])>=min(a['trkN'])+4 else 'NG keepsRecording %s'%h2)
    print('OK shownAgain' if all(s['trkOn']) and s['trkN']==h2['trkN'] and s['trkShow'] else 'NG shownAgain %s'%s)
    t=await pg.evaluate("document.getElementById('b-rec').textContent")
    await pg.evaluate("document.getElementById('b-rec').click()");p2=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).trkShow")
    print('OK label' if t=='航跡 表示' and p2 is False else 'NG label %s %s'%(t,p2))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
