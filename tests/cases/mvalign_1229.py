import os,asyncio
# 2026-12-29 総司令「左のアイコンは左、右は右…等間隔で整列」「お団子のように並ぶ」「置いてはならないエリアを指で指定（端末ごと）」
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
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    R="(id=>{const r=document.getElementById(id).getBoundingClientRect();return[r.left,r.top,r.right,r.bottom].map(Math.round)})"
    a=await E("""(()=>{const P=__qa.pref();P.mvpos={favq:{x:0.12,y:0.40},'b-layq':{x:0.10,y:0.41}};document.body.classList.add('mvedit');
     const par=document.getElementById('favq').offsetParent.getBoundingClientRect();__qa.mvSnap(document.getElementById('favq'));__qa.mvSnap(document.getElementById('b-layq'));
     const f=%s('favq'),l=%s('b-layq');return{par:[par.left,par.top],f,l}})()"""%(R,R))
    f,l=a['f'],a['l'];ov=f[0]<l[2] and f[2]>l[0] and f[1]<l[3] and f[3]>l[1]
    print('OK snapEdge' if abs(f[0]-a['par'][0]-8)<=2 and abs(l[0]-a['par'][0]-8)<=2 and not ov else 'NG snapEdge %s ov=%s'%(a,ov))
    c=await E("""(()=>{const P=__qa.pref();P.mvpos={favq:{x:0.85,y:0.30},'b-layq':{x:0.84,y:0.33},back:{x:0.1,y:0.9}};document.querySelectorAll('.mvok').forEach(()=>0);
     __qa.mvAlignAll();const f=%s('favq'),l=%s('b-layq'),bk=%s('back'),par=document.getElementById('favq').offsetParent.getBoundingClientRect();return{f,l,bk,pr:Math.round(par.right),pb:Math.round(par.bottom)}})()"""%(R,R,R))
    f,l=c['f'],c['l'];gap=min(abs(l[1]-f[3]),abs(f[1]-l[3]))
    print('OK alignAll' if abs(c['pr']-f[2]-8)<=2 and abs(c['pr']-l[2]-8)<=2 and gap>=6 and gap<=10 and abs(c['pb']-c['bk'][3]-8)<=2 else 'NG alignAll %s gap=%s'%(c,gap))
    g=await E("""(()=>{const P=__qa.pref();P.nogo={p:[{x:0,y:0.3,w:0.2,h:0.15}]};P.mvpos={favq:{x:0.05,y:0.34}};__qa.mvSnap(document.getElementById('favq'));const f=%s('favq'),Z=__qa.ngRects()[0];
     const hit=f[0]<Z.r&&f[2]>Z.l&&f[1]<Z.b&&f[3]>Z.t;return{f,Z,hit}})()"""%R)
    await pg.screenshot(path='/tmp/w/mvalign.png')
    print('OK nogo' if not g['hit'] else 'NG nogo %s'%g)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
