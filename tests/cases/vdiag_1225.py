import os,asyncio
# 2026-12-25 総司令「マイクは赤くなって聞いているように見えるけど、話しても無反応」：聞き取れずに終わったら理由を出す・🎤は本来のタップ
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
MOCK="""window.__mode='none';class FSR{constructor(){this.lang='';}start(){const m=window.__mode;setTimeout(()=>{if(m!=='quiet'&&this.onaudiostart)this.onaudiostart();
 if(m==='err'&&this.onerror)this.onerror({error:'audio-capture'});
 if(m==='ok'){this.onspeechstart&&this.onspeechstart();const alt=[{transcript:'はいコックピットヘルプ'}];alt.isFinal=true;const res=[alt];this.onresult({resultIndex:0,results:res})}
 setTimeout(()=>this.onend&&this.onend(),50)},100)}stop(){setTimeout(()=>this.onend&&this.onend(),10)}};window.webkitSpeechRecognition=FSR;window.SpeechRecognition=FSR;"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844},has_touch=True);await ctx.add_init_script(MOCK);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    R={}
    for m in ['quiet','none','err','ok']:
      await E("m=>{window.__mode=m;document.getElementById('msg').textContent='';document.getElementById('mic').click()}",m);await pg.wait_for_timeout(500)
      R[m]=await E("document.getElementById('msg').textContent")
    print('OK whyQuiet' if 'マイクの音が届いていません' in R['quiet'] else 'NG whyQuiet %s'%R['quiet'])
    print('OK whyNoVoice' if '声を拾えませんでした' in R['none'] else 'NG whyNoVoice %s'%R['none'])
    print('OK whyErr' if 'マイクが使えません' in R['err'] else 'NG whyErr %s'%R['err'])
    print('OK heard' if '聞き取れませんでした' not in R['ok'] else 'NG heard %s'%R['ok'])
    ft=await E("""(()=>{const t=document.getElementById('mic');return !!t.closest('#mic,#b-vc,[data-ntap]')})()""")
    print('OK nativeTap' if ft else 'NG nativeTap')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
