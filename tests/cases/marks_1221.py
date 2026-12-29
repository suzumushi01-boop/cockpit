import os,asyncio,json
# 2026-12-21 総司令「お気に入りは🈁」「🛰️は🈁の下、🌏は🛰️の下」「水槽モードは❎」「マークをカスタマイズ」「🚧長押しでマークの場所を動かす」
#   「歩行者信号は交差点の真ん中に一つ」「縮尺を今の倍に小刻みに」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 交差点の四隅の歩行者信号（4つ・約20m四方）と、少し離れた別の歩行者信号1つ
SIGJ={"elements":[{"type":"node","id":i+1,"lat":35.69400+dy,"lon":139.98300+dx,"tags":{"highway":"crossing","crossing":"traffic_signals"}} for i,(dy,dx) in enumerate([(0.0001,0.0001),(-0.0001,0.0001),(0.0001,-0.0001),(-0.0001,-0.0001),(0.0010,0.0010)])]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if ('/ovp?' in u or 'interpreter' in u) and 'traffic_signals' in u and 'level_crossing' not in u:return await r.fulfill(body=json.dumps(SIGJ),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify({layoutP:'2',sig:true}))}")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(800)
    r=await E("(()=>{const g=id=>document.getElementById(id).getBoundingClientRect();const f=g('favq'),s=g('b-sat');return [document.getElementById('favq').textContent,document.getElementById('b-aqua').textContent,(Math.abs(f.left-s.left)<2&&s.top>f.bottom-2)||(()=>{const e=document.getElementById('b-sat'),q=document.elementFromPoint(s.left+s.width/2,s.top+s.height/2);return !!q&&(q===e||e.contains(q))})(),document.getElementById('mv-big').textContent,!!document.getElementById('mv-mini')]})()")
    print('OK icons' if r==['🈁','❎',True,'🚧',True] else 'NG icons %s'%r)
    # 絵を変える
    await E("(()=>{const i=document.querySelector('#ico-set [data-ico=fav]');i.value='⭐';i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    r=await E("document.getElementById('favq').textContent")
    await E("(()=>{const i=document.querySelector('#ico-set [data-ico=fav]');i.value='';i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    r2=await E("document.getElementById('favq').textContent")
    print('OK icoCustom' if r=='⭐' and r2=='🈁' else 'NG icoCustom %s %s'%(r,r2))
    # 🚧 長押し→🈁を動かす→🚧タップで終わり→位置を覚える
    m=await E("(()=>{const r=document.getElementById('mv-big').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await pg.mouse.move(*m);await pg.mouse.down();await pg.wait_for_timeout(750);await pg.mouse.up();await pg.wait_for_timeout(150)
    ed=await E("document.body.classList.contains('mvedit')")
    f=await E("(()=>{const r=document.getElementById('favq').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await pg.mouse.move(*f);await pg.mouse.down();await pg.mouse.move(f[0]+150,f[1]+40,steps=8);await pg.mouse.up();await pg.wait_for_timeout(150)
    f2=await E("(()=>{const r=document.getElementById('favq').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await pg.mouse.click(*m);await pg.wait_for_timeout(150)
    r=await E("[document.body.classList.contains('mvedit'),JSON.parse(localStorage.getItem('cockpitnav')).mvpos]")
    print('OK mover' if ed and abs(f2[0]-f[0]-150)<4 and abs(f2[1]-f[1]-40)<4 and r[0] is False and r[1] and 'favq' in r[1] else 'NG mover %s %s %s %s'%(ed,f,f2,r))
    await E("document.getElementById('mvpos-rst').click()");await pg.wait_for_timeout(100)
    f3=await E("(()=>{const r=document.getElementById('favq').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    print('OK moverReset' if abs(f3[0]-f[0])<2 and abs(f3[1]-f[1])<2 else 'NG moverReset %s %s'%(f,f3))
    # 縮尺：1/6 段ずつ（2026-12-21 夜 総司令「もっと細かく」）
    z0=await E("__qa.viewCfg('big').z");await E("document.querySelector('#zbx-big [data-zd=\"1\"]').click()");await pg.wait_for_timeout(200);z1=await E("__qa.viewCfg('big').z")
    print('OK zoomHalf' if abs(z1-z0-1/6)<1e-6 else 'NG zoomHalf %s %s'%(z0,z1))
    # 歩行者信号：四隅の4つは1つに
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9830,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("(()=>{const c=__qa.viewCfg('big');c.z=17})()");await E("__qa.setBig&&__qa.setBig({z:17})");await pg.wait_for_timeout(300)
    await E("__qa.sigLoad&&__qa.sigLoad(true)");await pg.wait_for_timeout(1500)
    n=await E("document.querySelectorAll('#nd .sigm.ped').length")
    print('OK pedOne' if n==2 else 'NG pedOne %s'%n)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
