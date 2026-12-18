import os,asyncio
# 2026-12-17 総司令「ナビも飛行機の読み上げも、それぞれ別に様々な声を選べるように」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("""window.__sp=[];window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'ios',Plugins:{TextToSpeech:{speak:o=>{window.__sp.push([o.voice,o.pitch,o.rate,o.text.slice(0,4)].join(':'));return Promise.resolve()},stop:()=>Promise.resolve(),
      getSupportedVoices:()=>Promise.resolve({voices:[{name:'Kyoko',lang:'ja-JP',voiceURI:'com.apple.voice.compact.ja-JP.Kyoko'},{name:'Otoya（拡張）',lang:'ja-JP',voiceURI:'com.apple.voice.enhanced.ja-JP.Otoya'},{name:'O-ren',lang:'ja-JP',voiceURI:'x'},{name:'Samantha',lang:'en-US',voiceURI:'y'}]})}}};
      localStorage.setItem('cockpitnav',JSON.stringify({voice:true,course:'full'}))""")
    await pg.goto('https://app/');await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await pg.evaluate("fillVoices()")
    o=await pg.evaluate("[...document.getElementById('v-ac').options].map(x=>x.textContent).join('|')")
    print('OK nativeList' if o=='案内と同じ声|Otoya（拡張）（高音質）|Kyoko|O-ren' else 'NG nativeList %s'%o)
    await pg.evaluate("""(()=>{const s=(id,v)=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('change'))};s('v-ja','Kyoko');s('v-ac','O-ren');s('v-ac-p','1.25');s('v-ac-r','1.15');s('v-ja-p','0.9')})()""")
    await pg.evaluate("window.__sp=[];say('次を右です');acOut('全日空 84便')");await pg.wait_for_timeout(4200)   # 2026-12-18 ナビの声のあいだは飛行機の声を待たせる
    r=await pg.evaluate("window.__sp.join('|')")
    print('OK perRole' if r=='0:0.9:1.05:次を右で|2:1.25:1.15:全日空 ' else 'NG perRole %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
