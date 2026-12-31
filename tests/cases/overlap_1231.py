import os,asyncio
# 2026-12-31 総司令（検査用の画面で確認）：案内中、🔄・🛣 が ⏫＋−⏬ の下に隠れる／案内カードの上に 🙈・🧭・🛰️ が乗る／iPad 横2画面で ✕ が隠れる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
VIS="""(id=>{const b=document.getElementById(id);if(!b||b.offsetParent===null)return -1;const r=b.getBoundingClientRect();let n=0,ok=0;for(let i=1;i<6;i++)for(let j=1;j<6;j++){const x=r.left+r.width*i/6,y=r.top+r.height*j/6;if(x<0||y<0||x>=innerWidth||y>=innerHeight)continue;n++;const e=document.elementFromPoint(x,y);if(e&&(e===b||b.contains(e)))ok++}return n?ok/n:0})"""
CARD="""(()=>{const c=document.getElementById('navc');if(!c||c.hidden)return['nocard'];const q=c.getBoundingClientRect();return[...c.offsetParent.querySelectorAll('.mvok,.mbtn')].filter(b=>b.offsetParent!==null&&!b.classList.contains('crowd')&&!b.closest('#navc,.zbx')&&b.id!=='gd-x').filter(b=>{const r=b.getBoundingClientRect();return r.width>0&&r.left<q.right-2&&r.right>q.left+2&&r.top<q.bottom-2&&r.bottom>q.top+2}).map(b=>b.id||b.textContent)})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    bad=[]
    for w,h,two in [(402,874,True),(375,812,True),(874,402,False),(874,402,True),(812,375,True),(1180,820,True),(820,1180,True)]:
      pg=await (await b.new_context(viewport={'width':w,'height':h})).new_page()
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
      await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
      shown=await E("(()=>{const w=document.getElementById('mwrap');return !(getComputedStyle(w).display==='none'||w.hidden)})()")
      if shown!=two:await E("document.getElementById('b-lay2').click()");await pg.wait_for_timeout(500)
      G="{P:[[35.70,139.90],[35.70,139.92]],prog:0,cum:[0,1800],turns:[],name:'x',id:'nav',r:{name:'x'},nav:{dest:{name:'テスト',lat:35.70,lon:139.92},dist:1800,dur:300}}"
      await E(f"(()=>{{const g={G};__qa.guideSet(g);document.body.classList.add('guiding');__qa.navCard(g,'↱ 380m先 斜め右 東京方面',1800)}})()");await pg.wait_for_timeout(1900)
      await E("__qa.setModeQ('fish')");await pg.wait_for_timeout(3200)
      for bid,nm in [('b-out','🎣ナビ'),('b-stq','🛑'),('b-xwq','🚸'),('b-mute','🔊'),('mic','🎤')]:
        v=await E(VIS+"('"+bid+"')");cr=await E("document.getElementById('"+bid+"').classList.contains('crowd')")
        if cr:v=1   # 空きが無い時は、わざと下に回して薄くしている（🔊・🎤・カードを押せる・読めるまま）
        if 0<=v<0.8:bad.append(f'{w}x{h}{" 2画面" if two else ""} {nm}{v:.0%}')
      rr=await E(VIS+"('b-rr')");hw=await E(VIS+"('b-hwsw')");cd=await E(CARD);gx=await E(VIS+"('gd-x')")
      tag=f"{w}x{h}{' 2画面' if two else ''}"
      if 0<=rr<0.8:bad.append(f'{tag} 🔄{rr:.0%}')
      if 0<=hw<0.8:bad.append(f'{tag} 🛣{hw:.0%}')
      if cd and cd!=['nocard']:bad.append(f'{tag} カードに{cd}')
      if 0<=gx<0.8:bad.append(f'{tag} ✕{gx:.0%}')
      await pg.close()
    print('OK noOverlap' if not bad else 'NG noOverlap %s'%bad)
    await b.close()
asyncio.run(main())
