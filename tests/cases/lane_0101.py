import os,asyncio
# 2027-01-01 総司令「右折専用レーンの案内は片側2車線以上だけ」「車線が減るのは進行方向にある場合だけ」「片側1車線で右折レーンがない信号は右折待ちへの追突に注意」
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
    run="""(W=>{const s=__qa.stQ;s.gps=true;s.lat=35.70;s.lon=139.98;s.trk=0;s.hdg=0;s.raw=null;const R=__qa.RIQ();R.said={};__qa.pref().rinfo={addr:true,road:true,lane:true};__qa.sigSetQ(W.sig||[]);
     const said=[];speechSynthesis.speak=u=>{if(u&&u.text)said.push(u.text)};const g=(a,b,dx)=>[[35.70+a,139.98+(dx||0)],[35.70+b,139.98+(dx||0)]];
     R.ways=W.w.map((x,i)=>({id:i+1,t:x[0],g:g(x[1],x[2],x[3])}));__qa.riNow();return R.lane.join(' / ')})"""
    # 片側1車線（上下2車線）→ 先で右折専用：言わない
    a=await E(run+"({w:[[{name:'X',highway:'secondary',lanes:'2'},-0.001,0.0005],[{name:'X',highway:'secondary',lanes:'3','lanes:forward':'2','lanes:backward':'1','turn:lanes:forward':'through|right'},0.0027,0.0031]]})")
    # 片側2車線 → 先で右折専用：言う
    a2=await E(run+"({w:[[{name:'X',highway:'primary',lanes:'4'},-0.001,0.0005],[{name:'X',highway:'primary',lanes:'5','lanes:forward':'3','lanes:backward':'2','turn:lanes:forward':'through|through|right'},0.0027,0.0031]]})")
    print('OK rightOnly2' if '右折専用' not in a and '右折専用' in a2 else 'NG rightOnly2 %s | %s'%(a,a2))
    # 車線減少：進む線の上なら言う・横に60mずれた同じ名前の道なら言わない・向きが逆の一方通行なら言わない
    d1=await E(run+"({w:[[{name:'Y',highway:'primary',oneway:'yes',lanes:'2'},-0.001,0.0005],[{name:'Y',highway:'primary',oneway:'yes',lanes:'1'},0.0027,0.0031]]})")
    d2=await E(run+"({w:[[{name:'Y',highway:'primary',oneway:'yes',lanes:'2'},-0.001,0.0005],[{name:'Y',highway:'primary',oneway:'yes',lanes:'1'},0.0027,0.0031,0.00066]]})")
    d3=await E(run+"({w:[[{name:'Y',highway:'primary',oneway:'yes',lanes:'2'},-0.001,0.0005],[{name:'Y',highway:'primary',oneway:'yes',lanes:'1'},0.0031,0.0027]]})")
    print('OK dropAhead' if '車線減少' in d1 and '車線減少' not in d2 and '車線減少' not in d3 else 'NG dropAhead %s | %s | %s'%(d1,d2,d3))
    # 片側1車線の幹線・250m先に信号・右折レーンなし → 注意。右折レーンあり・片側2車線・歩行者用信号なら言わない
    sig="[{la:35.7023,lo:139.98,ped:false}]"
    r1=await E(run+"({sig:"+sig+",w:[[{name:'Z',highway:'secondary',lanes:'2'},-0.001,0.004]]})")
    r2=await E(run+"({sig:"+sig+",w:[[{name:'Z',highway:'secondary',lanes:'2'},-0.001,0.0015],[{name:'Z',highway:'secondary',lanes:'3','lanes:forward':'2','lanes:backward':'1','turn:lanes:forward':'through|right'},0.0016,0.0023]]})")
    r3=await E(run+"({sig:"+sig+",w:[[{name:'Z',highway:'primary',lanes:'4'},-0.001,0.004]]})")
    r4=await E(run+"({sig:[{la:35.7023,lo:139.98,ped:true}],w:[[{name:'Z',highway:'secondary',lanes:'2'},-0.001,0.004]]})")
    print('OK noRightLane' if '右折レーンなし' in r1 and '右折レーンなし' not in r2 and '右折レーンなし' not in r3 and '右折レーンなし' not in r4 else 'NG noRightLane %s | %s | %s | %s'%(r1,r2,r3,r4))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
