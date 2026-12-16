import os,asyncio,json
# 2026-12-16 総司令「再起動のあと飛行機が見えない・前回のデータは残しておくといい」「地図の範囲の上限を15000kmに」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
AC={"ac":[{"hex":"86d1a2","flight":"JAL516  ","r":"JA8123","t":"A359","alt_baro":7000,"gs":270,"track":180,"lat":35.70,"lon":140.00},
 {"hex":"86d1a3","flight":"SKY723 ","r":"JA73NA","t":"B738","alt_baro":4000,"gs":240,"track":90,"lat":35.72,"lon":139.95}]}
MODE={'w':'ok'}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/?lat' in u:
        if MODE['w']=='ok':return await r.fulfill(body=json.dumps(AC),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
        await asyncio.sleep(20)   # 中継が固まる
        try:return await r.abort()
        except Exception:return
      return await r.abort()
    await ctx.route('**/*',route)
    async def boot():
      await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
      await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
      await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
      await pg.evaluate("document.querySelector('.tabs [data-pg=sky]').click()")
      if not await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').classList.contains('on')"):await pg.evaluate("document.querySelector('.pg[data-p=sky] [data-wx=ac]').click()")
    await boot();await pg.evaluate("document.getElementById('b-acst').click()");await pg.wait_for_timeout(3000)
    k=await pg.evaluate("(JSON.parse(localStorage.getItem('cockpitnav-aclast')||'{}').L||[]).length")
    print('OK acKeep' if k==2 else 'NG acKeep %s'%k)
    MODE['w']='hang';await boot();await pg.wait_for_timeout(3500)
    r=await pg.evaluate("[document.querySelectorAll('#nd .acm').length,document.getElementById('b-acst').textContent].join(';')")
    print('OK acRestore' if r.startswith('2;') and '前回の保存' in r else 'NG acRestore %s'%r)
    await pg.wait_for_timeout(9000)
    d=await pg.evaluate("String(window.acDiag||'')")
    print('OK acTimeout' if '中継:×' in d else 'NG acTimeout %s'%d)
    r=await pg.evaluate("(()=>{const i=document.getElementById('ac-dr');i.value='15000';i.dispatchEvent(new Event('change'));return [i.max,i.value,__qa.acDispM()].join(';')})()")
    print('OK acRange15000' if r=='15000;15000;15000000' else 'NG acRange15000 %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
