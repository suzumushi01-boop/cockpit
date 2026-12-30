import os,asyncio
# 2026-12-30 総司令「左の地図の自分の位置が上に行きすぎる」「現在地ボタンで縮尺が最大になり危険」「リルートの案内が地図を見えなくして危険。カードを小さく。リルートもワンタッチで」
#   「ワンタッチボタンの表示・非表示を一般道・高速道路・自由モードで各々設定」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{const w=document.getElementById('mwrap');if(getComputedStyle(w).display==='none'||w.hidden)document.getElementById('b-lay2').click()})()");await pg.wait_for_timeout(400)
    G="{P:[[36.40,139.73],[36.20,139.70],[35.90,139.60],[35.70,139.50]],prog:0,cum:[0,22000,56000,80000],turns:[],name:'x',id:'nav',r:{name:'x'},nav:{dest:{name:'x',lat:35.70,lon:139.50},dist:80000,dur:5000}}"
    f=await E(f"(()=>{{__qa.stQ.lat=36.40;__qa.stQ.lon=139.73;__qa.guideSet({G});const f=__qa.miniFit();return f?[f.c.lat,f.c.lng,f.z]:null}})()")
    print('OK miniCenter' if f and abs(f[0]-36.40)<1e-6 and abs(f[1]-139.73)<1e-6 and f[2]>=5 else 'NG miniCenter %s'%f)
    z=await E("(()=>{const m=__qa.Vq().mini.m;m.setZoom(9,{animate:false});document.getElementById('mback').click();return[m.getZoom()]})()")
    print('OK backKeepsZoom' if z==[9] else 'NG backKeepsZoom %s'%z)
    await E("__qa.ttAskQ({pts:[[36.4,139.73],[35.7,139.5]],roads:['国道4号'],dur:4000},{name:'x',lat:35.70,lon:139.50},2400,null)");await pg.wait_for_timeout(500)
    c=await E("(()=>{const b=document.getElementById('ttask').getBoundingClientRect();return[!document.getElementById('ttask').hidden,Math.round(b.height),Math.round(b.width),innerHeight]})()")
    print('OK smallCard' if c[0] and c[1]<=c[3]*0.32 and c[2]<=430 else 'NG smallCard %s'%c)
    await pg.wait_for_timeout(1700)
    r=await E("(()=>{const b=document.getElementById('b-rr');const vis=getComputedStyle(b).display!=='none';b.click();return[vis,document.getElementById('ttask').hidden]})()")
    print('OK rrOneTouch' if r==[True,True] else 'NG rrOneTouch %s'%r)
    # 走っている所で分ける：自由（案内なし）では🔄の設定と別
    pr=await E("""(()=>{const P=__qa.pref();P.btnProf=true;P.btnOffP={gen:{},hw:{fav:true},free:{fav:false,layq:true}};const a=__qa.btnProfNow(),o1=__qa.btnOffNow();__qa.guideSet(null);const b=__qa.btnProfNow(),o2=__qa.btnOffNow();return[a,!!o1.layq,b,!!o2.layq]})()""")
    await pg.wait_for_timeout(1700)
    cl=await E("document.body.classList.contains('nb-layq')")
    print('OK profiles' if pr==['gen',False,'free',True] and cl else 'NG profiles %s %s'%(pr,cl))
    await E("__qa.pref().btnProf=false")
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
