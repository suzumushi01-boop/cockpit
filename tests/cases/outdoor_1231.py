import os,asyncio,json
# 2026-12-31 07:50 総司令「釣り、登山モードを増設…ナビ、アシスタントを開発」「釣具屋、登山グッズショップも」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
OVP={"elements":[{"type":"node","lat":35.6010,"lon":139.9010,"tags":{"highway":"trailhead","name":"テスト登山口"}},{"type":"node","lat":35.6100,"lon":139.9100,"tags":{"amenity":"first_aid","name":"テスト救護所"}},{"type":"node","lat":35.6005,"lon":139.9002,"tags":{"shop":"outdoor","name":"テスト山道具"}},{"type":"node","lat":35.6020,"lon":139.9030,"tags":{"shop":"fishing","name":"テスト釣具"}},{"type":"node","lat":35.6030,"lon":139.9040,"tags":{"name":"テスト船宿"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass' in u:return await r.fulfill(body=json.dumps(OVP),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    G="(la,lo,sp,h)=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:la,longitude:lo,accuracy:5,altitude:5,speed:sp/3.6,heading:h}})"
    await E(f"({G})(35.6000,139.9000,0,0)")
    await E("__qa.Vq().big.m.setView([35.60,139.90],15,{animate:false})")
    a=await E("(()=>{const before=JSON.stringify(__qa.pref().poi.sub);__qa.setModeQ('mtn');return[__qa.pref().theme,__qa.pref().walk,!!__qa.pref().poi.sub.m_th,!!__qa.pref().poi.sub.m_shop,getComputedStyle(document.getElementById('b-out')).display,before]})()")
    await pg.wait_for_timeout(2500)
    n=await E("__qa.outNear('m_th',3).map(e=>e.nm)")
    print('OK mtnMode' if a[0]=='mtn' and a[1] and a[2] and a[3] and a[4]!='none' and n[:1]==['テスト登山口'] else 'NG mtnMode %s %s'%(a,n))
    u=await E("(()=>{document.getElementById('b-out').click();const sh=document.getElementById('sh-outd'),r=sh.querySelector('.shin').getBoundingClientRect(),ex=document.getElementById('sh-out');const t=document.getElementById('ou-body').textContent;return[!sh.hidden&&getComputedStyle(sh).display!=='none'&&r.height>100&&ex.hidden,t.includes('テスト登山口'),t.includes('携帯電話の電波'),t.includes('144MHz'),t.includes('テスト救護所'),document.querySelectorAll('#ou-body [data-ourl]').length]})()")
    print('OK assistant' if u==[True,True,True,True,True,4] else 'NG assistant %s'%u)
    v=await E(f"(()=>{{__qa.pref().vc='常時';({G})(35.6000,139.9000,0,0);const n0=__qa.sigs().length;__qa.vQuickQ(['ここドコモ圏外'],false);const e=__qa.sigs()[__qa.sigs().length-1];__qa.vQuickQ(['ここ144通じた'],false);const f=__qa.sigs()[__qa.sigs().length-1];__qa.vQuickQ(['取り消し'],false);return[__qa.sigs().length-n0,e.k,e.ok,f.k,f.ok]}})()")
    print('OK sigVoice' if v==[1,'docomo',False,'r144',True] else 'NG sigVoice %s'%v)
    w=await E("(()=>{let said='';const o=window.speechSynthesis;__qa.vQuickQ(['一番近い救護所'],false);return 1})()")
    await E("(()=>{document.getElementById('sh-outd').hidden=true;__qa.setModeQ('fish')})()");await pg.wait_for_timeout(2500)
    f=await E("[__qa.pref().theme,__qa.pref().walk,!!__qa.pref().poi.sub.f_tackle,!__qa.pref().poi.sub.m_th,__qa.outNear('f_yado',1).map(e=>e.nm),__qa.outNear('f_tackle',1).map(e=>e.nm)]")
    print('OK fishMode' if f[0]=='fish' and not f[1] and f[2] and f[3] and f[4]==['テスト船宿'] and f[5]==['テスト釣具'] else 'NG fishMode %s'%f)
    r=await E("(()=>{__qa.setModeQ('car');return[__qa.pref().theme,!!__qa.pref().poi.sub.f_tackle,getComputedStyle(document.getElementById('b-out')).display]})()")
    print('OK restore' if r[0] in (None,'') and not r[1] and r[2]=='none' else 'NG restore %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
