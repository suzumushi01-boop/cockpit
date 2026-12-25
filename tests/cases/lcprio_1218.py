import os,asyncio,json
# 2026-12-18 総司令「音声はナビを最優先、飛行機の読み上げは止めてナビ・速度コール・横断歩道を優先」「踏切注意もアナウンス」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
EL={"elements":[{"type":"node","id":1,"lat":35.69450,"lon":139.98310,"tags":{"highway":"crossing","crossing":"uncontrolled"}},
 {"type":"node","id":5,"lat":35.69480,"lon":139.98311,"tags":{"railway":"level_crossing"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'level_crossing' in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})")
    await pg.evaluate("__qa.xwLoad(true)");await pg.wait_for_timeout(800)
    n=await pg.evaluate("Object.values(__qa.xwC.c).reduce((a,e)=>a+e.p.filter(p=>p[3]===1).length,0)")
    print('OK lcLoad' if n==1 else 'NG lcLoad %s'%n)
    m=await pg.evaluate("(()=>{window.__vLog=[];const st=__qa.stQ;st.spd=60;st.trk=0;st.lat=35.6940;st.lon=139.9831;st.gps=true;__qa.xwC.last=0;return __qa.xwCheck()})()");w=await pg.evaluate("document.getElementById('xwarn').textContent");lg=await pg.evaluate("__vLog.join('|')")
    print('OK lcAlert' if str(m).startswith('lc') and '踏切' in w and '踏切です' in lg else 'NG lcAlert %s %s %s'%(m,w,lg))
    t=await pg.evaluate("document.getElementById('b-lc').click();document.getElementById('b-lc').textContent")
    m2=await pg.evaluate("(()=>{__qa.xwC.last=0;__qa.xwC.said={};const st=__qa.stQ;st.spd=60;st.trk=0;st.lat=35.6940;st.lon=139.9831;st.gps=true;return __qa.xwCheck()})()")   # 12/25：試験の画面では本物の GPS がエラーを返して st.gps が途中で false に戻ることがあり不安定だった。直前にそろえて同じ処理の中で確かめる
    print('OK lcOff' if t=='踏切 注意 OFF' and m2==60 else 'NG lcOff %s %s'%(t,m2))
    # 優先：飛行機の声は、ほかの声で止まり、優先の声の間は始まらない
    v=await pg.evaluate("__qa.vOn()")
    if not v:await pg.evaluate("document.getElementById('b-voice').click()")
    await pg.evaluate("window.__vLog=[];window.__prioUntil=0;window.__sayUntil=0;__qa.acSayNow('日本航空1便、3時の方向です')")
    a1=await pg.evaluate("[__vLog.join('|'),window.__acUntil>Date.now()]")
    await pg.evaluate("window.__vLog=[];say('300メートル先、右です')")
    a2=await pg.evaluate("__vLog.join('|')")
    print('OK acStopByNav' if 'ja:日本航空1便' in a1[0] and a1[1] and a2.startswith('acstop') and 'ja:300メートル先' in a2 else 'NG acStopByNav %s %s'%(a1,a2))
    await pg.evaluate("window.__vLog=[];__qa.acSayNow('全日空2便、9時の方向です')")
    a3=await pg.evaluate("__vLog.join('|')");await pg.wait_for_timeout(5500);a4=await pg.evaluate("__vLog.join('|')")
    print('OK acWait' if 'ja:全日空2便' not in a3 and 'ja:全日空2便' in a4 else 'NG acWait %s / %s'%(a3,a4))
    await pg.evaluate("window.__prioUntil=0;window.__sayUntil=0;__qa.acSayNow('日本航空3便');window.__vLog=[];sayEn('Stopped')");a5=await pg.evaluate("__vLog.join('|')")
    print('OK acStopBySpd' if a5=='en:Stopped|acstop' else 'NG acStopBySpd %s'%a5)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
