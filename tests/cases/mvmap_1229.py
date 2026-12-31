import os,asyncio
# 2026-12-29 総司令「2画面の時は選んでいる地図にメニュー、置かないエリアも地図ごと」「縦と横もそれぞれ」「機種別・OneDriveで呼び出し/送り込み」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    a=await E("""(()=>{document.body.classList.add('mvedit');__qa.selSet('mini');__qa.mvBarPos();const m=document.getElementById('nd').getBoundingClientRect(),r=document.getElementById('mv-bar').getBoundingClientRect();   /* 12/31 08:41 小地図を整える時は、帯は大地図の側 */
      const P=__qa.pref();P.nogo={p:[{x:0,y:0,w:.1,h:.1}],'p:mini':[{x:.5,y:.6,w:.2,h:.1}]};return{m:[m.top,m.bottom,m.width],r:[r.top,r.bottom,r.width],two:__qa.mv2(),ed:__qa.edMap(),in:r.top>=m.top-2&&r.bottom<=m.bottom+2&&true,tg:document.getElementById('mv-tg').textContent,nm:__qa.ngList('mini').length,nb:__qa.ngList('big').length}})()""")
    print('OK barOnMini' if a['two'] and a['ed']=='mini' and a['in'] and '小地図' in a['tg'] and a['nm']==1 and a['nb']==1 else 'NG barOnMini %s'%a)
    bx=await E("(()=>{const r=document.getElementById('nd').getBoundingClientRect();return[r.left+r.width*0.45,r.top+r.height*0.5]})()")
    await pg.mouse.move(bx[0],bx[1]);await pg.mouse.down();await pg.wait_for_timeout(800);await pg.mouse.up();await pg.wait_for_timeout(300)
    lp=await E("({ed:__qa.edMap(),pin:!!(document.getElementById('pin')&&!document.getElementById('pin').hidden&&document.getElementById('pin').offsetWidth)})")
    print('OK longNoSwitch' if lp['ed']=='mini' and not lp['pin'] else 'NG longNoSwitch %s'%lp)
    tg=await E("(()=>{document.body.classList.add('mvedit');__qa.selSet('big');__qa.mvBarPos();document.getElementById('mv-tg').click();const a=__qa.edMap(),r=document.getElementById('nd').getBoundingClientRect(),b=document.getElementById('mv-bar').getBoundingClientRect();document.getElementById('mv-tg').click();return[a,b.top>=r.top-2&&b.bottom<=r.bottom+2,__qa.edMap()]})()")
    print('OK tgSwitch' if tg==['mini',True,'big'] else 'NG tgSwitch %s'%tg)
    await pg.mouse.click(bx[0],bx[1]);await pg.wait_for_timeout(700)
    c=await E("""(()=>{const n=document.getElementById('mwrap').getBoundingClientRect(),r=document.getElementById('mv-bar').getBoundingClientRect();return{ed:__qa.edMap(),in:r.top>=n.top-2&&r.bottom<=n.bottom+2,tg:document.getElementById('mv-tg').textContent,z:document.querySelectorAll('.ngz').length}})()""")
    print('OK tapBig' if c['ed']=='big' and c['in'] and '大地図' in c['tg'] and c['z']==1 else 'NG tapBig %s'%c)
    await E("(()=>{const P=__qa.pref();P.mvpos={favq:{x:.1,y:.3}};P.mvposK='p'})()")
    await pg.set_viewport_size({'width':874,'height':402});await pg.wait_for_timeout(600)
    d=await E("(()=>{const P=__qa.pref();const pk=Object.keys(P.mvposO||{}).find(k=>k[0]==='p'&&P.mvposO[k]);const r={k:(P.mvposK||'')[0],o:pk&&P.mvposO[pk].favq.x,c:P.mvpos.favq.x};P.mvpos.favq.x=.5;return r})()")
    await pg.set_viewport_size({'width':402,'height':874});await pg.wait_for_timeout(600)
    e=await E("(()=>{const P=__qa.pref();const lk=Object.keys(P.mvposO||{}).find(k=>k[0]==='l'&&k.length===2&&P.mvposO[k]);return{k:(P.mvposK||'')[0],c:P.mvpos.favq.x,l:lk&&P.mvposO[lk].favq.x}})()")
    print('OK oriPos' if d['k']=='l' and d['o']==0.1 and d['c']==0.1 and e['k']=='p' and e['c']==0.1 and e['l']==0.5 else 'NG oriPos %s %s'%(d,e))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
