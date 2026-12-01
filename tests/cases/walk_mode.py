import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-02 総司令の希望：徒歩モード（ボタンで手動切替）。歩く道で道案内・車向けの声を止める・歩く用の画面・歩いた道を記録（縦向きでも残す）
ROUTE={'code':'Ok','routes':[{'distance':420,'duration':300,'geometry':{'type':'LineString','coordinates':[[139.80,35.60],[139.801,35.601],[139.802,35.603]]},'legs':[{'steps':[]}]}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':375,'height':812});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));R=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/route/v1/' in u:R.append(u);return await r.fulfill(body=json.dumps(ROUTE),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    # 縦向き（375幅）でも上の帯にボタンが収まる
    fit=await E("(()=>{const b=['b-wmode','b-lay2','b-menu'].map(i=>document.getElementById(i).getBoundingClientRect());return b.every(r=>r.width>0&&r.right<=innerWidth+1)})()")
    print('OK headerFits' if fit else 'NG headerFits')
    z0=await E("__qa.pref().walk")
    await E("document.getElementById('b-wmode').click()");await pg.wait_for_timeout(400)
    s=await E("({w:__qa.pref().walk,body:document.body.classList.contains('walk'),on:document.getElementById('b-wmode').classList.contains('on'),panel:!document.getElementById('n-walk').hidden,z:__qa.bigZ(),voice:__qa.vOn()})")
    print('OK toggleOn' if s['w'] and s['body'] and s['on'] and s['panel'] and not z0 else 'NG toggleOn %s'%s)
    print('OK walkZoom' if s['z']==18 else 'NG walkZoom %s'%s)
    print('OK voicePortrait' if s['voice'] else 'NG voicePortrait %s'%s)   # 縦向きでも声で案内する（車のときは縦向きで声を止める）
    # 縦向きでも歩いた道を残し、徒歩の印を付ける・歩いた距離と歩数
    await E("__qa.setTrips([])")
    for i in range(5):await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:%f,longitude:139.80,accuracy:5,altitude:10,speed:1.3,heading:0}})"%(35.60+0.0005*i));await pg.wait_for_timeout(60)
    await E("__qa.walkDist()")
    t=await E("(()=>{const T=__qa.tripsNow(),c=T[T.length-1];return{n:T.length,walk:!!(c&&c.walk),pts:c?c.pts.length:0,d:document.getElementById('n-wd').textContent,st:document.getElementById('n-ws').textContent}})()")
    print('OK recPortrait' if t['n']==1 and t['walk'] and t['pts']>=4 and float(t['d'])>0.15 and int(t['st'].replace(',',''))>200 else 'NG recPortrait %s'%t)
    # 歩いた道は紫系で描く（古さの見せ方は車と同じ）
    st=await E("[__qa.pastStyle(86400000,false,true).color,__qa.pastStyle(86400000,false,false).color,__qa.pastStyle(200*86400000,false,true).color]")
    print('OK walkColor' if st==['#b48cff','#2ecc71','#d9c2ff'] else 'NG walkColor %s'%st)
    # 歩く道の道案内（徒歩用の経路）・渋滞の比較や裏道は使わない
    R.clear();await E("__qa.osrm([[35.60,139.80],[35.603,139.802]])")
    print('OK footRoute' if R and 'routing.openstreetmap.de/routed-foot/' in R[0] else 'NG footRoute %s'%R)
    # 車向けの声（Stopped・速度コール・渋滞・裏道・まぶしさ）は出さない。道案内の声は出す
    lg=await E("(()=>{const L=window.__vLog=[];__qa.setPref({amode:'voice'});__qa.sayEnAuto('Stopped','down');__qa.carSay('この先で渋滞があります','tfc');__qa.sayAuto('まもなく、右です','r2');return L})()")
    print('OK carVoiceOff' if lg==['ja:まもなく、右です'] else 'NG carVoiceOff %s'%lg)
    # 車に戻すと縮尺も戻り、また車の道で案内・車の声も出る
    await E("document.getElementById('b-wmode').click()");await pg.wait_for_timeout(400)
    R.clear();await E("__qa.osrm([[35.60,139.80],[35.603,139.802]])")
    lg2=await E("(()=>{const L=window.__vLog=[];__qa.sayEnAuto('Stopped','down');return L})()")
    s2=await E("({w:!!__qa.pref().walk,panel:!document.getElementById('n-walk').hidden})")
    print('OK backToCar' if not s2['w'] and not s2['panel'] and R and 'project-osrm.org' in R[0] and lg2==['en:Stopped'] else 'NG backToCar %s %s %s'%(s2,R,lg2))
    await pg.reload();await pg.wait_for_timeout(900)
    await E("document.getElementById('b-wmode').click()");await pg.wait_for_timeout(300);await pg.reload();await pg.wait_for_timeout(900)
    print('OK remembered' if await E("!!__qa.pref().walk&&document.body.classList.contains('walk')") else 'NG remembered')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
