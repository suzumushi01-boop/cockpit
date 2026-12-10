import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 電車モードの画面（総司令 2026-12-10「地図が見えない」）：速さと運行情報は地図のいちばん上・それぞれ表示/非表示、向きの矢印はいちばん下、一斉に音を消す/出すボタン
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice',train:true}));window.__vLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1500)
    E=pg.evaluate
    r=await E("""(()=>{const n=document.getElementById('nd').getBoundingClientRect(),t=document.getElementById('trn').getBoundingClientRect(),b=document.getElementById('trbar').getBoundingClientRect(),s=document.querySelector('#trbar .seatrow').getBoundingClientRect();
      return{top:t.top-n.top,bot:n.bottom-b.bottom,seatLow:s.top>n.top+n.height*0.7,seatN:document.querySelectorAll('#trbar [data-seat]').length,inTop:document.querySelectorAll('#trn [data-seat]').length}})()""")
    print('OK layout' if r['top']<12 and r['bot']<16 and r['seatLow'] and r['seatN']==5 and r['inTop']==0 else 'NG layout %s'%r)
    c=lambda k:E("document.querySelector('#trbar [data-tb=%s]').click()"%k)
    await c('spd');t=await E("document.getElementById('trn').textContent")
    print('OK spdOff' if 'TRAIN' not in t and not await E("document.getElementById('trn').hidden") else 'NG spdOff %s'%t)
    await c('info');print('OK bothOff' if await E("document.getElementById('trn').hidden") else 'NG bothOff')
    await c('spd');await c('info');t=await E("document.getElementById('trn').textContent")
    sv=await E("JSON.parse(localStorage.getItem('cockpitnav'))")
    print('OK bothOn' if 'TRAIN' in t and sv.get('trSpd') and sv.get('trInfo') else 'NG bothOn')
    await c('snd');m=await E("[document.querySelector('#trbar [data-tb=snd]').textContent,JSON.parse(localStorage.getItem('cockpitnav')).voice]")
    n0=len(await E("__vLog.slice()"));await E("__qa&&__qa.say?__qa.say('テスト'):0")
    print('OK mute' if m[0]=='🔇 消音' and m[1] is False else 'NG mute %s'%m)
    await c('snd');m=await E("document.querySelector('#trbar [data-tb=snd]').textContent")
    print('OK unmute' if m=='🔊 音あり' else 'NG unmute %s'%m)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
