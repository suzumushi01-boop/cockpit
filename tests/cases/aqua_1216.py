import os,asyncio
# 2026-12-16 総司令「水槽モード（時刻・気温・飛行機・字幕以外を一括で隠し、すぐ戻せる）」「表示パターン①〜⑩」「上の黒い余白が大きすぎる」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    V="(()=>{const v=id=>{const e=document.querySelector(id);return e&&e.getBoundingClientRect().width>0&&getComputedStyle(e).display!=='none'?1:0};return [v('.bar'),v('.pfd'),v('#mic'),v('#clk'),v('#t-temp'),v('#b-aqua'),v('#modeseg')].join('')})()"
    a=await pg.evaluate(V);h0=await pg.evaluate("document.getElementById('nd').getBoundingClientRect().height")
    await pg.click('#b-aqua');await pg.wait_for_timeout(600);b1=await pg.evaluate(V);h1=await pg.evaluate("document.getElementById('nd').getBoundingClientRect().height")
    await pg.screenshot(path='/tmp/aqua.png')
    e0=await pg.evaluate("getComputedStyle(document.getElementById('aqsub')).display")
    print('OK aquaMute' if await pg.evaluate("__qa.vOn()")==False else 'NG aquaMute')   # 2026-12-18 総司令「水槽モードでは音は消して」
    print('OK aquaNoPlaceholder' if e0=='none' else 'NG aquaNoPlaceholder %s'%e0)   # 2026-12-17 総司令：読み上げがないときの案内の文は出さない
    await pg.evaluate("window.__sayUntil=0")
    sb=await pg.evaluate("__qa.acOutT('全日空557便、はねだ発 函館行き、ボーイング787、2時の方向、約8キロ、千葉県船橋市あたり');[getComputedStyle(document.getElementById('aqsub')).display,document.getElementById('aqsub').textContent.includes('函館行き'),getComputedStyle(document.getElementById('msg')).whiteSpace].join(',')")
    print('OK aquaSub' if sb=='block,true,normal' and 'normal' else 'NG aquaSub %s'%sb)
    await pg.evaluate("__aqReset();aqSub('テスト')");await pg.wait_for_timeout(4600)
    print('OK aquaSubHide' if await pg.evaluate("getComputedStyle(document.getElementById('aqsub')).display")=='none' else 'NG aquaSubHide')
    # 2026-12-18 総司令「水槽モードでは一便ずつ。読み上げと同じ時間だけ」
    await pg.evaluate("__aqReset()");await pg.evaluate("aqSub('大韓航空 755便、済州発 中部行き。エア・ドゥ 44便、新千歳発 はねだ行き。')");await pg.wait_for_timeout(300)
    t1=await pg.evaluate("document.getElementById('aqsub').textContent")
    await pg.wait_for_timeout(4200);t2=await pg.evaluate("document.getElementById('aqsub').textContent")
    print('OK aquaOneByOne' if '大韓航空' in t1 and 'エア・ドゥ' not in t1 and 'エア・ドゥ' in t2 and '大韓航空' not in t2 else 'NG aquaOneByOne %s / %s'%(t1,t2))
    await pg.click('#b-aqr');await pg.click('#b-aqw');await pg.wait_for_timeout(200)
    ly=await pg.evaluate("[document.querySelector('.pg[data-p=wx] [data-wx=rain]')?1:0,__qa.prefQ.aqRain,__qa.prefQ.aqWind,getComputedStyle(document.querySelector('#nd .ndc.wx')).display].join(',')")
    await pg.click('#b-aqua');await pg.wait_for_timeout(600);c=await pg.evaluate(V)
    ly2=await pg.evaluate("[getComputedStyle(document.getElementById('b-aqr')).display].join(',')")
    print('OK aquaLay' if ly=='1,true,true,block' and ly2=='none' else 'NG aquaLay %s %s'%(ly,ly2))
    print('OK aqua' if a=='1111111' and b1=='0001110' and h1>h0+150 and c=='1111111' else 'NG aqua %s %s %s %s %s'%(a,b1,c,h0,h1))
    await pg.evaluate("__qa.prefQ.reg=true;document.getElementById('b-pat').click()");await pg.wait_for_timeout(200)
    await pg.fill('[data-pn=\"2\"]','職場');await pg.click('[data-psave=\"2\"]');await pg.wait_for_timeout(200)
    sn=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav-pat'))[2]")
    await pg.evaluate("__qa.prefQ.reg=false;localStorage.setItem('cockpitnav',JSON.stringify(__qa.prefQ))")
    await pg.click('[data-pload=\"2\"]');await pg.wait_for_timeout(2500)
    r=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).reg")
    print('OK pattern' if sn['name']=='職場' and sn['p'].get('reg')==True and 'ttKey' not in sn['p'] and r==True else 'NG pattern %s %s'%(sn['name'],r))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
