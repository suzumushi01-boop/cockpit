# 2026-12-13 総司令「機種名と何時の方向をまた」：飛び方が変わったときも機種・方向を言う
import os,asyncio,re
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 飛び方の読み上げ（総司令 2026-12-01）：新しく近づいた便は飛び方も添える。近くの便が着陸進入・離陸・待機・着陸やり直しに変わったら一言。同じ内容はくり返さない。上昇・降下・旋回への変化は読まない
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({amode:'voice'}));window.__sayLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("__qa.setSt({gps:true,lat:35.62,lon:139.87,hdg:0,trk:0})")   # 羽田の北東約12km
    A="{id:'a1',cs:'JAL920',ty:'A359',lat:35.6254,lon:139.873,alt:900,trk:225,gs:230,vr:-240}"   # 羽田へ降りていく便
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    L=await E("__sayLog.slice()");print('OK firstWithPhase' if len(L)==1 and 'はねだへ着陸進入' in L[0] else 'NG firstWithPhase %s'%L)
    for _ in range(3):await E("__qa.acTest([%s])"%A)
    print('OK noRepeat' if len(await E("__sayLog.slice()"))==1 else 'NG noRepeat')
    B0="{id:'b1',cs:'ANA618',ty:'A21N',lat:35.6254,lon:139.873,alt:2500,trk:225,gs:300,vr:-400}"   # まだ高い：降下中
    for _ in range(3):await E("__qa.acTest([%s])"%B0)
    B1="{id:'b1',cs:'ANA618',ty:'A21N',lat:35.6254,lon:139.873,alt:1500,trk:225,gs:280,vr:-300}"   # 1,800m未満になった：着陸進入へ変化
    await E("__qa.acTest([%s])"%B1)
    L=await E("__sayLog.slice()");print('OK change' if len(L)==3 and 'ANA' not in L[2] and 'はねだへ着陸進入' in L[2] and 'A321neo' in L[2] and '時の方向' in L[2] else 'NG change %s'%L)
    B2="{id:'b1',cs:'ANA618',ty:'A21N',lat:35.6254,lon:139.873,alt:1500,trk:120,gs:280,vr:0}"   # 旋回・水平：読まない
    for _ in range(2):await E("__qa.acTest([%s])"%B2)
    print('OK quietMinor' if len(await E("__sayLog.slice()"))==3 else 'NG quietMinor %s'%(await E("__sayLog.slice()")))
    # 2026-12-05 総司令：飛び方が変わったときも、便名の次に出発地と行き先を言う
    await E("__qa.acRtSet('SKY101',{s:'CTS-HND',ok:true,t:Date.now()})")
    C0="{id:'c1',cs:'SKY101',ty:'B738',lat:35.6254,lon:139.873,alt:2500,trk:225,gs:300,vr:-400}"
    for _ in range(3):await E("__qa.acTest([%s])"%C0)
    L=await E("__sayLog.slice()");n0=len(L)
    print('OK introRoute' if n0>=4 and '新千歳発 はねだ行き' in L[-1] else 'NG introRoute %s'%L[3:])
    C1="{id:'c1',cs:'SKY101',ty:'B738',lat:35.6254,lon:139.873,alt:1500,trk:225,gs:280,vr:-300}"
    await E("__qa.acTest([%s])"%C1)
    L=await E("__sayLog.slice()")
    print('OK changeRoute' if len(L)==n0+1 and re.search(r'新千歳発 はねだ行き、737-800、1時の方向、(約\d+キロ|1キロ以内)、はねだへ着陸進入',L[-1]) else 'NG changeRoute %s'%L[n0:])
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
