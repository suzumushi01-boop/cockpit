import os,asyncio
# 2026-12-25 総司令「iPhoneは消音にはなってない」：縦画面で声で話しかけたら、返事を声で出す（縦は声を出さない決まりの例外）。🔊/🔇は今の状態を出す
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
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("window.__spk=[];speechSynthesis.speak=function(u){__spk.push(u&&u.text||'')}")
    r0=await E("(()=>{window.__vTalkAt=0;__qa.say('縦のテスト');return __spk.filter(Boolean)})()")
    print('OK portSilent' if r0==[] else 'NG portSilent %s'%r0)
    await E("__qa.onVoice(['はいコックピット'],true)");r1=await E("__spk.slice()")
    print('OK talkSpeaks' if any('どうしましたか' in x for x in r1) else 'NG talkSpeaks %s'%r1)
    m=await E("(()=>{const b=document.getElementById('b-mute');const a=b.textContent;b.click();const c=b.textContent;b.click();return[a,c,b.textContent]})()")
    print('OK muteIcon' if m==['🔊','🔇','🔊'] else 'NG muteIcon %s'%m)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
