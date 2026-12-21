import os,asyncio,json
# 2026-12-21 総司令「曲がった先の信号のない横断歩道をアラートしてしまう箇所がある。そこはアラートをキャンセルする登録を」
#   「制限速度の目安（地図に無い道は道の種類から）」「縮尺、この二枚の間も細かく、あと2段階くらい刻んで」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
LON=139.98310
EL={"elements":[{"type":"node","id":1,"lat":35.69480,"lon":LON,"tags":{"highway":"crossing","crossing":"uncontrolled"}},{"type":"node","id":9,"lat":35.69480,"lon":LON+0.00002,"tags":{"railway":"level_crossing"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'crossing' in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("__qa.xwLoad(true)");await pg.wait_for_timeout(800)
    await E("document.getElementById('b-lc').textContent.includes('OFF')&&document.getElementById('b-lc').click()")
    chk="(a)=>{const st=__qa.stQ;st.spd=40;st.trk=0;st.lat=a[0];st.lon=a[1];st.gps=true;__qa.xwC.last=0;__qa.xwC.said={};return __qa.xwCheck()}"
    # 踏切を外して横断歩道だけ確かめる
    await E("(()=>{if(document.getElementById('b-lc').textContent.includes('ON'))document.getElementById('b-lc').click()})()")
    r1=await E(chk,[35.6940,LON])
    btn=await E("!!document.querySelector('#xwarn #xw-mute')")
    await E("document.getElementById('xw-mute').click()");await pg.wait_for_timeout(100)
    d=await E("JSON.parse(localStorage.getItem('cockpitnav-xwu')||'[]')")
    r2=await E(chk,[35.6940,LON])
    print('OK muteFromAlert' if r1==100 and btn and len(d)==1 and d[0].get('m')==1 and r2 is None else 'NG muteFromAlert %s %s %s %s'%(r1,btn,d,r2))
    # 踏切は止めない
    await E("document.getElementById('b-lc').click()")
    r3=await E(chk,[35.6940,LON])
    print('OK lcNotMuted' if r3=='lc100' else 'NG lcNotMuted %s'%r3)
    await E("document.getElementById('b-lc').click()")
    # 長押しの地点ダイアログ：🔕 の付け外し
    await E("__qa.pinOpen({lat:35.69481,lng:139.98311})");await pg.wait_for_timeout(600)
    has=await E("[!!document.getElementById('pin-xwmdel'),!!document.getElementById('pin-xwm')]")
    if has==[True,False]:
      await E("document.getElementById('pin-xwmdel').click()");r4=await E(chk,[35.6940,LON])
      ok=r4==100
    else: ok=False;r4=None
    print('OK pinUnmute' if ok else 'NG pinUnmute %s %s'%(has,r4))
    # 制限速度の目安
    L=await E("""[{maxspeed:'40',highway:'residential'},{highway:'residential'},{highway:'residential',lanes:'2'},{highway:'primary'},{highway:'tertiary',lanes:'1'},{highway:'motorway'},{highway:'motorway_link'},{highway:'trunk',motorroad:'yes'},{highway:'unclassified',lane_markings:'yes'}].map(t=>{const r=__qa.limOf(t);return r.v+(r.e?'?':'')})""")
    print('OK limEst' if L==['40','30?','60?','60?','30?','100?','60?','60?','60?'] else 'NG limEst %s'%L)
    # 縮尺：＋1回で 1/6
    z=await E("(()=>{const m=__qa.bigM();m.setZoom(15,{animate:false});document.getElementById('b-zi').click();return m.getZoom()})()")
    print('OK zoomStep' if abs(z-(15+1/6))<0.01 else 'NG zoomStep %s'%z)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
