import os,json,asyncio,time
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-24 総司令「古い走行も点線のままずっと残す。リセットは点線だけ消すか全部消すかを選べる」
DAY=86400000;NOW=int(time.time()*1000)
def trip(i,age,lat,keep=False):return {'id':NOW-age-i,'start':NOW-age-600000,'end':NOW-age,'dist':3000,'keep':keep,'show':True,'pts':[[lat,139.90+0.001*k] for k in range(30)]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    old=[trip(1,90*DAY,35.80),trip(2,3*DAY,35.81)]
    await ctx.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('cockpitnav-trips',%s)}"%json.dumps(json.dumps(old)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    o=await E("__qa.oldT()");tl=await E("__qa.tripsN()")
    print('OK purgeKeepsLine' if len(o)==1 and tl==1 and len(o[0]['p'])==2 else 'NG purgeKeepsLine %s %s'%(len(o),tl))   # 60日で一覧から消えた走行も、線は間引いて残る
    print('OK oldShown' if (await E("__qa.pastCount()"))[0]==2 else 'NG oldShown %s'%await E("__qa.pastCount()"))
    T=[trip(1,2*DAY,35.70),trip(2,15*DAY,35.71),trip(3,200*DAY,35.72),trip(4,800*DAY,35.73,True)]
    await E("T=>__qa.setTrips(T)",T);st=(await E("__qa.pastStyles()"))[0]
    dots=[x for x in st if x[1]];sol=[x for x in st if not x[1]]
    D3=await E("__qa.pref().pastDef");old=[x for x in st if x[0]==st[0][0] and x[2]==st[0][2]]
    print('OK foreverDotted' if len(st)==5 and len([x for x in st if x[0]=='#8fd3ff'])==3 else 'NG foreverDotted %s'%st)   # 12/26：「古い」をすぎたもの（200日・800日・残した線）は「古い」の線で残る（前は「少し前」の線）
    await E("document.getElementById('b-preset').click()");await pg.wait_for_timeout(200)
    vis=await E("!document.getElementById('sh-hist').hidden")
    await E("document.getElementById('pr-dot').click()");c0=(await E("__qa.pastCount()"))[0]
    await E("document.getElementById('pr-dot').click()");c1=(await E("__qa.pastCount()"))[0]
    print('OK resetDot' if vis and c0==5 and c1==1 else 'NG resetDot %s %s %s'%(vis,c0,c1))   # 1回目は確かめ、2回目で点線だけ消える
    await E("document.getElementById('pr-undo').click()");u=(await E("__qa.pastCount()"))[0]
    await E("document.getElementById('pr-all').click()");await E("document.getElementById('pr-all').click()");a=(await E("__qa.pastCount()"))[0]
    tl2=await E("__qa.tripsN()")
    await E("T=>__qa.setTrips(T)",[trip(9,-120000,35.6)]+T);n=(await E("__qa.pastCount()"))[0]
    print('OK resetAll' if u==5 and a==0 and tl2==4 and n==1 else 'NG resetAll %s %s %s %s'%(u,a,tl2,n))   # 記録は消さず、消したあとの走行は出る
    await E("document.getElementById('pr-undo').click()")
    await E("document.getElementById('past-ever').click()");st2=(await E("__qa.pastStyles()"))[0]
    print('OK everOff' if len(st2)==4 and not await E("__qa.pref().pastEver") else 'NG everOff %s'%st2)   # OFF なら前のとおり「古い」をすぎたら消える
    print('OK inMenu' if await E("!!document.querySelector('#b-preset')") else 'NG inMenu')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
