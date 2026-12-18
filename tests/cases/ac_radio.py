import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 飛行機ラジオ（総司令 2026-12-09）：洗車中に画面を消して、縦でも横でも飛行機の読み上げを聞く。
# 縦向き（ふだんは声が自動でオフ）・徒歩モードでも、ラジオ中は飛行機を声で読む。止めると縦向きの自動オフに戻る
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice',acVoice:'normal',walk:true}));window.__sayLog=[];window.__vLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate;await E("__qa.setSt({gps:true,lat:35.20,lon:139.00,hdg:0,trk:0})")
    A="{id:'r1',cs:'SKY711',ty:'B738',lat:35.21,lon:139.00,alt:4000,trk:90,gs:500,vr:-300}"
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    print('OK offSilent' if not any('スカイマーク' in x for x in await E("__vLog.slice()")) else 'NG offSilent')
    await E("document.getElementById('b-acradio').click()")
    lab=await E("document.getElementById('b-acradio').textContent");vb=await E("document.getElementById('b-voice').textContent")
    print('OK label' if lab=='飛行機ラジオ ON' and vb=='音声 ON（ラジオ）' else 'NG label %s %s'%(lab,vb))
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    await pg.wait_for_timeout(8000)   # 2026-12-18 「飛行機ラジオを始めます」の声が終わるまで飛行機の声は待つ
    V=await E("__vLog.slice()")
    print('OK portraitSays' if any('スカイマーク' in x for x in V) else 'NG portraitSays %s'%V)
    s=await E("navigator.audioSession?navigator.audioSession.type:'playback'");print('OK playback' if s=='playback' else 'NG playback %s'%s)
    await E("document.getElementById('b-acradio').click()")
    print('OK off' if await E("document.getElementById('b-voice').textContent")=='音声 OFF（縦）' else 'NG off')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
