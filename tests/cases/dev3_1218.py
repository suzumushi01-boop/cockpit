import os,asyncio,json
# 2026-12-18 総司令「①iPhone16Pro ②iPhone11Pro黒 ③iPhone11Pro赤 から選ぶ。台ごとに設定を記憶して OneDrive に。メニュー・画面サイズ・飛行機の案内の設定を①②③から写して取り込めるように」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
SRC={'name':'iPhone16Pro','t':9e12,'p':{'menu2':{'tabs':[{'n':'テスト','g':[{'n':'G','i':['#b-set']}]}]},'acDR':150,'acVoice':'detail','vRate':1.3,'layoutL':'x','__adj':{'t':-8},'base':'夜'}}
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
    await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify({acDR:46,vRate:1.0,base:'標準',ttKey:'TT-SECRET-9'}));localStorage.setItem('cockpitnav-devs',JSON.stringify({ip16:%s}))}"%json.dumps(SRC))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('b-dev3').click()");await pg.wait_for_timeout(200)
    t=await pg.evaluate("document.getElementById('pat-dev').textContent")
    print('OK askPick' if 'どれか' in t and '①' in t and 'iPhone11Pro赤' in t else 'NG askPick %s'%t[:200])
    await pg.evaluate("document.querySelector('[data-dpick=ip11r]').click()");await pg.wait_for_timeout(200)
    r=await pg.evaluate("(()=>{const P=JSON.parse(localStorage.getItem('cockpitnav'));const D=JSON.parse(localStorage.getItem('cockpitnav-devs'));return [P.devSlot,P.devId,P.devName,!!D.ip11r,JSON.stringify(D.ip11r||{}).includes('TT-SECRET'),document.querySelector('[data-dpick=ip11r]').className,!!document.querySelector('[data-dload=ip16][data-dcat=menu]')]})()")
    print('OK pick' if r[:4]==['ip11r','ip11r','iPhone11Pro赤',True] and not r[4] and r[5]=='on' and r[6] else 'NG pick %s'%r)
    async def imp(cat):
      await pg.evaluate("document.getElementById('b-dev3').click()");await pg.wait_for_timeout(150)
      await pg.evaluate("(c)=>{const q=`[data-dload=ip16][data-dcat=${c}]`;document.querySelector(q).click();document.querySelector(q).click()}",cat)
      await pg.wait_for_timeout(1500)
      return await pg.evaluate("(()=>{const P=JSON.parse(localStorage.getItem('cockpitnav'));return [P.menu2?P.menu2.tabs[0].n:null,P.acDR,P.acVoice||null,P.vRate,P.layoutL||null,localStorage.getItem('cnAdj'),P.base,P.devSlot,P.ttKey]})()")
    r=await imp('menu')
    print('OK impMenu' if r[0]=='テスト' and r[1]==46 and r[3]==1.0 and r[6]=='標準' and r[7]=='ip11r' else 'NG impMenu %s'%r)
    r=await imp('ac')
    print('OK impAc' if r[1]==150 and r[2]=='detail' and r[3]==1.0 and r[6]=='標準' else 'NG impAc %s'%r)
    r=await imp('scr')
    print('OK impScr' if r[4]=='x' and r[5]=='{"t":-8}' and r[3]==1.0 else 'NG impScr %s'%r)
    r=await imp('voice')
    print('OK impVoice' if r[3]==1.3 and r[6]=='標準' else 'NG impVoice %s'%r)
    r=await imp('all')
    print('OK impAll' if r[6]=='夜' and r[7]=='ip11r' and r[8]=='TT-SECRET-9' else 'NG impAll %s'%r)
    await pg.evaluate("document.getElementById('b-dev3').click()");await pg.wait_for_timeout(150)
    await pg.evaluate("document.querySelector('[data-pundo]').click()");await pg.wait_for_timeout(1500)
    v=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).base")
    print('OK undo' if v=='標準' else 'NG undo %s'%v)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
