import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-11 総司令：読み上げる航空会社・種類を選ぶ（日本航空・全日空・そのほか日本・海外・軍用機・国交省の検査機・警察消防ヘリ・軍用ヘリ・そのほかのヘリ・そのほか）
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice',acVoice:'normal',acCatOff:{jal:1,frn:1}}));window.__sayLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("__qa.acOwnSet('p1','Tokyo Metropolitan Police Department');__qa.acOwnSet('h1','Asahi Shimbun')")
    c=await E("""[{id:'a',cs:'JAL123'},{id:'b',cs:'AKX401'},{id:'c',cs:'SKY711'},{id:'d',cs:'UAL837'},{id:'e',cs:'RCH123',mil:true},{id:'f',cs:'',reg:'JA002G'},
      {id:'p1',cs:'JA21MP',ty:'AS65'},{id:'m1',cs:'',ty:'UH1',mil:true},{id:'h1',cs:'JA6871',ty:'AS65'},{id:'h2',cs:'JA9999',ty:'AS65'},{id:'g',cs:'JA4123',ty:'C172'}].map(a=>__qa.acCat(a))""")
    print('OK cats' if c==['jal','ana','jpo','frn','mil','mlit','pfh','mheli','newsh','heli','oth'] else 'NG cats %s'%c)
    await E("__qa.setSt({gps:true,lat:35.20,lon:139.00,hdg:0,trk:0})")
    A=lambda i,cs:"{id:'%s',cs:'%s',ty:'B738',lat:35.21,lon:139.00,alt:4000,trk:90,gs:500,vr:0}"%(i,cs)
    for _ in range(4):await E("__qa.acTest([%s,%s,%s])"%(A('x1','JAL501'),A('x2','ANA21'),A('x3','UAL837')))
    j=' '.join(await E("__sayLog.slice()"))
    print('OK filter' if '全日空' in j and '日本航空' not in j and 'ユナイテッド' not in j else 'NG filter %s'%j)
    await E("document.getElementById('b-accat').click()");n=await E("document.querySelectorAll('#accat-list input').length");off=await E("[...document.querySelectorAll('#accat-list input')].filter(i=>!i.checked).map(i=>i.dataset.cat)")
    print('OK ui' if n==12 and off==['jal','frn'] else 'NG ui %s %s'%(n,off))
    await E("(()=>{const i=document.querySelector('#accat-list [data-cat=jal]');i.checked=true;i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    sv=await E("JSON.parse(localStorage.getItem('cockpitnav')).acCatOff")
    print('OK save' if sv=={'frn':1} else 'NG save %s'%sv)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
