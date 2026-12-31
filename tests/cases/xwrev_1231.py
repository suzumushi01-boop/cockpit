import os,asyncio,json
# 2026-12-31 16:30 総司令：登録した印の場所を航空写真で確かめて確定するフロー（候補つき）／進行方向の印だけ知らせる（曲がった先の印は言わない）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
OVP={"elements":[{"type":"node","lat":35.60010,"lon":139.90040,"tags":{"highway":"crossing","crossing":"uncontrolled"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass' in u and 'crossing' in u and 'around' in u:return await r.fulfill(body=json.dumps(OVP),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    G="(la,lo,sp,h)=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:la,longitude:lo,accuracy:5,altitude:5,speed:sp/3.6,heading:h}})"
    # 東向きの道（id1）を走っている。まっすぐ続く道（id2）、交差点で北へ曲がる道（id3）
    await E("__qa.riSet([{id:1,t:{highway:'residential'},g:[[35.6000,139.9000],[35.6000,139.9010]]},{id:2,t:{highway:'residential'},g:[[35.6000,139.9010],[35.6000,139.9020]]},{id:3,t:{highway:'residential'},g:[[35.6000,139.9010],[35.6010,139.9010]]}])")
    r=await E(f"(()=>{{({G})(35.6000,139.9002,30,90);__qa.riNow();const S=__qa.stQ;S.trk=90;return[__qa.xwOnPath([35.6000,139.9007]),__qa.xwOnPath([35.6000,139.9015]),__qa.xwOnPath([35.6004,139.9010]),__qa.xwOnPath([35.6006,139.9010])]}})()")
    print('OK onPath' if r==[True,True,False,False] else 'NG onPath %s'%r)
    # 曲がった先（北の道）にある自分の印は知らせない／まっすぐ先の印は知らせる
    a=await E(f"""(()=>{{const X=__qa.xwu();X.length=0;X.push({{id:1,lat:35.6005,lon:139.9010}});({G})(35.6000,139.9002,30,90);__qa.riNow();__qa.stQ.trk=90;const r1=__qa.xwCheckQ(Date.now()+100000);X.length=0;X.push({{id:2,lat:35.6000,lon:139.9009}});const r2=__qa.xwCheckQ(Date.now()+200000);return[r1,r2]}})()""")
    print('OK noTurnAlert' if a[0] is None and a[1] is not None else 'NG noTurnAlert %s'%a)
    # 12/31 20:42「横断歩道🚸も（向き）」：向きのある自分の横断歩道は、その向きに走る時だけ知らせる
    dd=await E(f"""(()=>{{const X=__qa.xwu();X.length=0;X.push({{id:7,lat:35.6000,lon:139.9008,h:270}});({G})(35.6000,139.9002,30,90);__qa.riNow();__qa.stQ.trk=90;const r1=__qa.xwCheckQ(Date.now()+300000);X.length=0;X.push({{id:8,lat:35.6000,lon:139.9008,h:90}});const r2=__qa.xwCheckQ(Date.now()+400000);X.length=0;X.push({{id:9,lat:35.6000,lon:139.9007,h:270,hb:1}});const r3=__qa.xwCheckQ(Date.now()+800000);return[r1,r2,r3]}})()""")
    print('OK xwDir' if dd[0] is None and dd[1] is not None and dd[2] is not None else 'NG xwDir %s'%dd)
    # 確かめるフロー：印を開く→候補が出る→候補1へ→確定で場所が変わり ok
    await E("(()=>{const X=__qa.xwu();X.length=0;X.push({id:5,lat:35.60030,lon:139.90060})})()")
    await E("document.getElementById('b-xwr').click()");await pg.wait_for_timeout(1500)
    c=await E("[!document.getElementById('sh-xwr').hidden,document.getElementById('xr-card').textContent,document.querySelectorAll('#xr-cmsg [data-xc]').length]")
    rot=await E("[getComputedStyle(document.getElementById('xr-rot')).display,getComputedStyle(document.getElementById('xr-both')).display]")
    print('OK rotForCrossing' if rot[0]!='none' and rot[1]!='none' else 'NG rotForCrossing %s'%rot)
    await E("document.querySelector('#xr-cmsg [data-xc]')&&document.querySelector('#xr-cmsg [data-xc]').click()");await E("__qa.xrOk()")
    o=await E("(()=>{const u=__qa.xwu().find(x=>x.id===5);return[u.ok,Math.abs(u.lat-35.6001)<2e-5,Math.abs(u.lon-139.9004)<2e-5]})()")
    print('OK reviewFlow' if c[0] and '横断歩道' in c[1] and c[2]>=1 and o==[1,True,True] else 'NG reviewFlow %s %s'%(c,o))
    # 12/31 18:24「マークも消えてしまった。ボタンで復活」：消しても「↩ 全部戻す」で戻る・確かめる前の場所に戻せる・住所の行
    z=await E("""(()=>{const X=__qa.xwu();const n0=X.length;document.getElementById('xr-only').checked=false;document.getElementById('xr-only').dispatchEvent(new Event('change'));const has=!!document.getElementById('xr-undo1'),addr=!!document.getElementById('xr-addr');
      const d=document.getElementById('xr-del');d.click();d.click();const n1=__qa.xwu().length;const r=document.getElementById('xr-restore');r.click();r.click();return[n0,n1,__qa.xwu().length,has,addr]})()""")
    print('OK restore' if z[1]==z[0]-1 and z[2]==z[0] and z[3] and z[4] else 'NG restore %s'%z)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
