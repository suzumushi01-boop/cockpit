import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 飛行機の声の3段階（総司令 2026-12-02）：詳細＝上昇・降下・旋回も読み、同じ便も5分ごとに紹介／普通＝紹介と着陸進入・離陸・待機・やり直し／最小＝待機と着陸やり直しだけ。ボタンで 普通→詳細→最小 と切り替え
async def run(p,mode):
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice',acVoice:'%s'}));window.__sayLog=[]"%mode)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate;await E("__qa.setSt({gps:true,lat:35.20,lon:139.00,hdg:0,trk:0})")
    async def tick(a,n=3):
      for _ in range(n):await E("__qa.acTest([%s])"%a)
    return pg,E,tick,errs,b
DESC="{id:'d1',cs:'SKY711',ty:'B738',lat:35.21,lon:139.00,alt:4000,trk:90,gs:500,vr:-300}"
TURN="{id:'d1',cs:'SKY711',ty:'B738',lat:35.21,lon:139.00,alt:4000,trk:180,gs:500,vr:-300}"
async def main():
  async with async_playwright() as p:
    E2=[]
    # 詳細
    pg,E,tick,errs,b=await run(p,'detail');await tick(DESC)
    L=await E("__sayLog.slice()");print('OK detailIntro' if len(L)==1 and '降下中' in L[0] else 'NG detailIntro %s'%L)
    await E("__qa.acTrSet('d1',[[35.21,139.0,Date.now()-60e3,4300,90]])");await tick(TURN,1)
    L=await E("__sayLog.slice()");print('OK detailMinor' if len(L)==2 and '降下中・旋回' in L[1] else 'NG detailMinor %s'%L)
    await E("__qa.acAge(6*60e3)");await tick(TURN,1)
    L=await E("__sayLog.slice()");print('OK detailAgain' if len(L)==3 and 'スカイマーク' in L[2] else 'NG detailAgain %s'%L)
    E2+=errs;await b.close()
    # 最小
    pg,E,tick,errs,b=await run(p,'min');await tick(DESC)
    print('OK minNoIntro' if len(await E("__sayLog.slice()"))==0 else 'NG minNoIntro')
    await E("""__qa.acTrSet('d1',Array.from({length:12},(_,i)=>{const t=Date.now()-(11-i)*40e3,g=i*45;return[35.21+0.03*Math.cos(g*Math.PI/180),139.0+0.03*Math.sin(g*Math.PI/180),t,3000,(g+90)%360]}))""")
    await tick("{id:'d1',cs:'SKY711',ty:'B738',lat:35.21,lon:139.00,alt:3000,trk:0,gs:400,vr:0}",1)
    L=await E("__sayLog.slice()");print('OK minHold' if len(L)==1 and '上空で待機中' in L[0] else 'NG minHold %s'%L)
    # ボタンで切り替え：最小 → 普通 → 詳細
    await E("document.getElementById('b-acv').click()");t1=await E("document.getElementById('b-acv').textContent")
    await E("document.getElementById('b-acv').click()");t2=await E("document.getElementById('b-acv').textContent")
    sv=await E("JSON.parse(localStorage.getItem('cockpitnav')).acVoice")
    print('OK button' if t1=='飛行機の声 普通' and t2=='飛行機の声 詳細' and sv=='detail' else 'NG button %s %s %s'%(t1,t2,sv))
    E2+=errs;await b.close()
    print('ERR',E2[:2])
asyncio.run(main())
