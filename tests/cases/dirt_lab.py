import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-03 総司令承認（Issue #129）・あいとの共同研究：汚れの画像解析（試験）。清浄基準からの画像差分指数、保留は null、写真のGPSは読まない、写真そのものは送らない
MK='''async(kind)=>{const c=document.createElement('canvas');c.width=800;c.height=600;const g=c.getContext('2d');
 let s=7;const rnd=()=>{s=(s*16807)%2147483647;return s/2147483647};
 g.fillStyle='#e9ecef';g.fillRect(0,0,800,600);for(let i=0;i<4000;i++){g.fillStyle='rgba(200,205,210,.25)';g.fillRect(rnd()*800,rnd()*600,2,2)}
 if(kind==='dirty'){for(let i=0;i<2500;i++){g.fillStyle='rgba(120,110,95,.9)';g.beginPath();g.arc(rnd()*800,rnd()*600,1.5+rnd()*2,0,7);g.fill()}}
 if(kind==='glare'){g.fillStyle='#fff';g.fillRect(0,0,800,400)}
 const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.95));let f=new File([b],kind+'.jpg',{type:'image/jpeg',lastModified:Date.parse('2026-12-01T08:00:00+09:00')});
 if(kind==='blur'){const c2=document.createElement('canvas');c2.width=800;c2.height=600;const g2=c2.getContext('2d');g2.filter='blur(6px)';const im=await createImageBitmap(f);g2.drawImage(im,0,0);const b2=await new Promise(r=>c2.toBlob(r,'image/jpeg',.95));f=new File([b2],'blur.jpg',{type:'image/jpeg',lastModified:Date.parse('2026-12-02T08:00:00+09:00')})}
 return f}'''
EXIF='''()=>{const enc=s=>[...s].map(c=>c.charCodeAt(0));const dt=enc('2026:11:30 07:45:10\\0'),oz=enc('+09:00\\0');
 // II* TIFF：IFD0 に ExifIFD と GPS の場所、Exif IFD に DateTimeOriginal と OffsetTimeOriginal
 const t=[];const p16=v=>t.push(v&255,v>>8),p32=v=>t.push(v&255,(v>>8)&255,(v>>16)&255,v>>>24);
 t.push(0x49,0x49);p16(42);p32(8);p16(2);p16(0x8769);p16(4);p32(1);p32(38);p16(0x8825);p16(4);p32(1);p32(999);p32(0);
 p16(2);p16(0x9003);p16(2);p32(20);p32(68);p16(0x9011);p16(2);p32(7);p32(88);p32(0);t.push(...dt);t.push(...oz);
 const app=[0xFF,0xE1,0,0,0x45,0x78,0x69,0x66,0,0,...t];const L=app.length-2;app[2]=L>>8;app[3]=L&255;
 const u=new Uint8Array([0xFF,0xD8,...app,0xFF,0xD9]);const r=__qa.dtExifTime(u.buffer);return r&&{iso:new Date(r.ms).toISOString(),src:r.src}}'''
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    OD={}
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));NET=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u:
        path=u.split('/root:')[1] if '/root:' in u else u
        if r.request.method=='PUT':OD[path.split(':/content')[0]]=r.request.post_data;return await r.fulfill(status=201,body='{}',content_type='application/json')
        return await r.fulfill(status=404,body='{}')
      NET.append(u);return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    ex=await E(EXIF)
    print('OK exifTime' if ex and ex['iso']=='2026-11-29T22:45:10.000Z' and ex['src']=='exif' else 'NG exifTime %s'%ex)
    # 清浄の基準（乾燥後）→ 汚れた写真 → 指数が上がる。同じきれいな写真なら低い
    async def run(kind,state,base):
      await E(f"async()=>{{const f=await ({MK})('{kind}');await __qa.dtLoad(f);__qa.dtSetRoi({{x:.1,y:.1,w:.8,h:.8}})}}")
      return await E(f"async()=>{{const o=await __qa.dtRun({{part:'rg',state:'{state}',base:{str(base).lower()},hl:''}});return o&&{{index:o.index,hold:o.hold,base:o.base,feat:o.feat,taken:o.taken,src:o.takenSrc}}}}")
    bad=await E("async()=>{const f=await ("+MK+")('clean');await __qa.dtLoad(f);return await __qa.dtRun({part:'rg',state:'pre',base:true,hl:''})}")
    print('OK baseOnlyDry' if bad is None else 'NG baseOnlyDry %s'%bad)   # 洗車前の写真は基準にできない
    nb=await run('clean','usual',False)
    print('OK holdNoBase' if nb and nb['index'] is None and '基準なし' in nb['hold'] else 'NG holdNoBase %s'%nb)
    b0=await run('clean','dry',True)
    print('OK baseline' if b0 and b0['index']==0 and b0['base'] else 'NG baseline %s'%b0)
    c1=await run('clean','usual',False)
    d1=await run('dirty','usual',False)
    print('OK cleanLow' if c1 and c1['index'] is not None and c1['index']<=15 else 'NG cleanLow %s'%c1)
    print('OK dirtyHigh' if d1 and d1['index'] is not None and d1['index']>=40 else 'NG dirtyHigh %s'%d1)
    bl=await run('blur','usual',False)
    print('OK holdBlur' if bl and bl['index'] is None and 'ピンぼけ' in bl['hold'] else 'NG holdBlur %s'%bl)
    gl=await run('glare','usual',False)
    print('OK holdGlare' if gl and gl['index'] is None and '反射' in gl['hold'] else 'NG holdGlare %s'%gl)
    rw=await run('dirty','rinse',False)
    print('OK holdWet' if rw and rw['index'] is None and '濡れ' in rw['hold'] else 'NG holdWet %s'%rw)
    # 記録には写真そのもの・GPSを持たない（数値と文章だけ）
    obs=await E("__qa.dtObs()")
    js=json.dumps(obs,ensure_ascii=False)
    print('OK noImage' if 'data:image' not in js and 'gps' not in js.lower() and all(len(o['sha256'])==64 for o in obs) else 'NG noImage')
    # 走行中は解析しない
    mv=await E("async()=>{__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.69,longitude:139.98,accuracy:5,altitude:10,speed:15,heading:0}});await new Promise(r=>setTimeout(r,200));const f=await ("+MK+")('clean');await __qa.dtLoad(f);return await __qa.dtRun({part:'hood',state:'usual',base:false,hl:''})}")
    print('OK noWhileMoving' if mv is None else 'NG noWhileMoving %s'%mv)
    # 写真のあいだの天気（気象日誌から）
    await E("""()=>{const h={time:[]};const K=['temperature_2m','dew_point_2m','relative_humidity_2m','precipitation_probability','precipitation','wind_speed_10m','wind_direction_10m','wind_gusts_10m','cloud_cover','is_day','visibility','pressure_msl','shortwave_radiation'];K.forEach(k=>h[k]=[]);
      for(const d of['2026-11-30','2026-12-01','2026-12-02'])for(let i=0;i<24;i++){h.time.push(d+'T'+String(i).padStart(2,'0')+':00');h.temperature_2m.push(8);h.dew_point_2m.push(4);h.relative_humidity_2m.push(70);h.precipitation_probability.push(20);h.precipitation.push(d==='2026-12-01'&&i<6?1:0);h.wind_speed_10m.push(2);h.wind_direction_10m.push(0);h.wind_gusts_10m.push(d==='2026-12-01'?12:4);h.cloud_cover.push(30);h.is_day.push(i>6&&i<17?1:0);h.visibility.push(20000);h.pressure_msl.push(1015);h.shortwave_radiation.push(0)}
      return __qa.wxdSave(h,'era5',35.69,139.98)}""")
    w=await E("__qa.dtWx(Date.parse('2026-11-30T08:00:00+09:00'),Date.parse('2026-12-02T08:00:00+09:00'))")
    print('OK intervalWx' if w and w['days']==3 and abs(w['pr']-6)<.01 and w['gust']==12 and w['miss']==0 else 'NG intervalWx %s'%w)
    # OneDrive：数値と文章だけを月ごとに送る
    await E("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await E("__qa.dtPush()");await pg.wait_for_timeout(600)
    ks=[k for k in OD if '/wash/obs/' in k]
    ok=bool(ks) and all(json.loads(OD[k]).get('app')=='cockpit-nav-wash' and 'data:image' not in OD[k] for k in ks)
    print('OK oneDrive' if ok else 'NG oneDrive %s'%list(OD))
    # 画面：WX TREND の「🚗 汚れ」から開く
    await E("document.getElementById('b-wxg')&&document.getElementById('b-wxg').click()");await pg.wait_for_timeout(300)
    await E("document.getElementById('wxg-dirt').click()");await pg.wait_for_timeout(300)
    ui=await E("({on:document.getElementById('dirt').classList.contains('on'),items:document.querySelectorAll('#dt-list .it').length,parts:document.getElementById('dt-part').options.length,note:document.querySelector('#dirt .sub').textContent})")
    await pg.screenshot(path='/tmp/dirt.png')
    print('OK screen' if ui['on'] and ui['items']>=6 and ui['parts']==30 and '汚れ度ではありません' in ui['note'] else 'NG screen %s'%ui)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
