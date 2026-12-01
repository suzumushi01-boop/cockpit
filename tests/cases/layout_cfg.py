import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-01 総司令の希望：①渋滞は「オフ」も同じ切り替えで選べる ②上の帯のボタン1回で1画面・2画面 ③1画面・2画面それぞれで縮尺・地図の種類・渋滞の段階を覚えて、切り替えると前回の設定に戻る
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify({ttKey:'TESTKEY-0000-0000',trSrc:{tf:1,ti:0,hf:0}}))}")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    E=pg.evaluate;W=pg.wait_for_timeout
    # ① 渋滞のオフ
    seen=[]
    for _ in range(4):
      await E("document.getElementById('b-trlv').click()");await W(150);seen.append(await E("document.getElementById('b-trlv').textContent"))
    off=[x for x in seen if 'オフ' in x]
    await E("__qa.setBig({trLv:3})");await W(200);n3=await E("__qa.trLayers()");await E("__qa.setBig({trLv:0})");await W(200);n0=await E("__qa.trLayers()")
    opt=await E("[...document.getElementById('tr-lv').options].map(o=>o.textContent)")
    print('OK trafficOff' if off and n3[0]==0 and n0[0]>=1 and any('オフ' in o for o in opt) else 'NG trafficOff %s %s %s %s'%(seen,n3,n0,opt))
    # ② 上の帯のボタン
    t0=await E("document.getElementById('b-lay2').textContent");await E("document.getElementById('b-lay2').click()");await W(600)
    one=await E("document.body.classList.contains('one')");t1=await E("document.getElementById('b-lay2').textContent")
    print('OK headerToggle' if one and '1画面' in t1 and '2画面' in t0 else 'NG headerToggle %s %s %s'%(t0,t1,one))
    # ③ 画面ごとの設定（いまは1画面）
    await E("__qa.setBig({z:12,base:'地形',trLv:3})")
    await E("document.getElementById('b-lay2').click()");await W(600);c2=await E("(c=>[c.z,c.base,c.trLv])(__qa.bigCfg())")   # 2画面へ：1回目なので切り替える前の値（最初の設定）
    await E("__qa.setBig({z:14,base:'航空写真',trLv:1})")
    await E("document.getElementById('b-lay2').click()");await W(600);c1=await E("(c=>[c.z,c.base,c.trLv])(__qa.bigCfg())")
    await E("document.getElementById('b-lay2').click()");await W(600);c2b=await E("(c=>[c.z,c.base,c.trLv])(__qa.bigCfg())")
    print('OK perLayout' if c1==[12,'地形',3] and c2b==[14,'航空写真',1] and c2!=[12,'地形',3] else 'NG perLayout %s %s %s'%(c2,c1,c2b))
    await pg.reload();await W(1000);r=await E("[document.body.classList.contains('one'),(c=>[c.z,c.base,c.trLv])(__qa.bigCfg())]")
    print('OK remembered' if r==[False,[14,'航空写真',1]] else 'NG remembered %s'%r)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
