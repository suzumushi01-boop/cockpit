import os,asyncio
# 2026-12-27 総司令「目的地登録をする際に編集が効かない」「登録したけど変化がない。出来たかどうかわからん」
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
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("""(()=>{const F=__qa.favsQ();F.length=0;[['ラーメン 津田沼',35.69,140.02],['永楽',35.701,139.981],['エコ・ピア薬円台店',35.72,140.05],['あおば食堂',35.75,140.10]].forEach((x,i)=>F.push({id:'q'+i,name:x[0],lat:x[1],lon:x[2],cat:[4,4,3,8][i],star:[0,2,3,1][i]}));__qa.favOpen();__qa.fmDraw();__qa.drawFav()})()""")
    await E("document.getElementById('f-here').click()");await pg.wait_for_timeout(200)
    await E("(()=>{const i=document.querySelector('[data-rname]');i.value='スターバックス テスト';i.dispatchEvent(new Event('input',{bubbles:true}));const c=document.querySelector('[data-rcat]');c.value='5';c.dispatchEvent(new Event('change',{bubbles:true}));document.querySelector('#f-sort [data-fsort=a]').click()})()")
    k=await E("({n:document.querySelector('[data-rname]').value,c:document.querySelector('[data-rcat]').value})")
    n0=await E("__qa.favsQ().length")
    await E("document.querySelector('[data-rok]').click()");await pg.wait_for_timeout(200)
    d=await E("(()=>{const b=document.getElementById('d-regdone');const F=__qa.favsQ();const f=F[F.length-1];return{box:!!b&&b.textContent,n:F.length,name:f.name,cat:f.cat}})()")
    await E("document.querySelector('[data-rok]')&&document.querySelector('[data-rok]').click()");n2=await E("__qa.favsQ().length")
    print('OK regKeep' if k=={'n':'スターバックス テスト','c':'5'} and d['n']==n0+1 and d['name']=='スターバックス テスト' and d['cat']==5 and d['box'] and '登録しました' in d['box'] and n2==n0+1 else 'NG regKeep %s %s %s %s'%(k,n0,d,n2))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
