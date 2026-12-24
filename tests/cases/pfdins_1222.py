import os,asyncio
# 2026-12-22 総司令「左上のコンパスはオンオフ可能？」「全て各々にオンオフ可能だと嬉しいにゃ。場所も変更出来るようにしてほしいにゃ」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':1280,'height':600})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    R="id=>{const e=document.getElementById(id);if(!e.getClientRects().length)return null;const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]}"
    a0=await E("(R=>['pi-spd','pi-adi','pi-alt','pi-hdgt'].map(R))("+R+")")
    labs=await E("[...document.querySelectorAll('.pg [data-ins]')].map(b=>b.textContent)")
    # 2026-12-23 総司令「コンパスや姿勢のオンオフはどうやるの？」：いつものメニュー（道路・鉄道・飛行機・天気・その他）の「その他」に並ぶ
    um=await pg.evaluate("(()=>{const t=[...document.querySelectorAll('.tabs [data-pg^=u]')].find(b=>b.textContent==='その他'),d=[...document.querySelectorAll('.tabs [data-pg^=u]')].find(b=>b.textContent==='道路');if(!t||!d)return null;const tx=id=>(document.querySelector('.bsc .pg[data-p='+id+']')||{}).textContent||'';return[tx(t.dataset.pg),tx(d.dataset.pg)]})()")
    print('OK inMenu' if um is None or (all(x in um[0] for x in ['方向板（小）','速度テープ ON','姿勢指示器 ON','高度テープ ON','方位テープ ON']) and all(x in um[1] for x in ['💴 高速と下道','🛣 出口を比べる'])) else 'NG inMenu %s'%[x[-300:] for x in um])
    print('OK shown' if all(a0) and labs==['速度テープ ON','姿勢指示器 ON','高度テープ ON','方位テープ ON'] else 'NG shown %s %s'%(a0,labs))
    # それぞれ別々に隠せる。速度を隠しても姿勢指示器の場所はずれない
    await E("document.querySelector('[data-ins=spd]').click()");await pg.wait_for_timeout(200)
    a1=await E("(R=>['pi-spd','pi-adi','pi-alt','pi-hdgt'].map(R))("+R+")")
    print('OK hideOne' if a1[0] is None and a1[1]==a0[1] and a1[2]==a0[2] and a1[3]==a0[3] else 'NG hideOne %s %s'%(a0,a1))
    for k in ['adi','alt','hdgt']:await E(f"document.querySelector('[data-ins={k}]').click()")
    await pg.wait_for_timeout(200)
    a2=await E("(R=>['pi-spd','pi-adi','pi-alt','pi-hdgt'].map(R))("+R+")")
    labs=await E("[...document.querySelectorAll('.pg [data-ins]')].map(b=>b.textContent)")
    mt=await E("document.getElementById('mwrap').style.getPropertyValue('--mtop')")
    print('OK hideAll' if a2==[None]*4 and all(x.endswith('OFF') for x in labs) and mt=='0px' else 'NG hideAll %s %s %s'%(a2,labs,mt))
    for k in ['spd','adi','alt','hdgt']:await E(f"document.querySelector('[data-ins={k}]').click()")
    await pg.wait_for_timeout(200)
    # 移動モードで姿勢指示器を動かす：大きさはそのまま・動かした先に残る
    await E("document.body.classList.add('mvedit')")
    x,y,w,h=a0[1];await pg.mouse.move(x+w/2,y+h/2);await pg.mouse.down();await pg.mouse.move(x+w/2+60,y+h/2+40,steps=4);await pg.mouse.move(x+w/2+150,y+h/2+200,steps=6);await pg.mouse.up()
    await pg.wait_for_timeout(200)
    a3=await E("("+R+")('pi-adi')");cls=await E("document.getElementById('pi-adi').classList.contains('mvd')")
    ok=cls and abs(a3[0]-(x+150))<=3 and abs(a3[1]-(y+200))<=3 and abs(a3[2]-w)<=3 and abs(a3[3]-h)<=3
    print('OK moved' if ok else 'NG moved %s %s %s'%(a0[1],a3,cls))
    await E("document.body.classList.remove('mvedit')")
    await E("document.querySelector('[data-ins=hdgt]').click()")
    await pg.reload();await pg.wait_for_timeout(900);await E("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    a4=await E("(R=>['pi-adi','pi-hdgt'].map(R))("+R+")")
    print('OK kept' if a4[1] is None and a4[0] and abs(a4[0][0]-a3[0])<=3 and abs(a4[0][1]-a3[1])<=3 and abs(a4[0][2]-w)<=3 else 'NG kept %s %s'%(a4,a3))
    # 「元の位置に戻す」で計器も戻る
    await E("document.getElementById('mvpos-rst').click();document.querySelector('[data-ins=hdgt]').click()");await pg.wait_for_timeout(200)
    a5=await E("("+R+")('pi-adi')")
    print('OK reset' if a5==a0[1] else 'NG reset %s %s'%(a5,a0[1]))
    # 2026-12-24 計器を長押しすると ON/OFF の画面が開き、そこで隠せる
    await E("(()=>{const s=document.getElementById('start');if(s)s.remove();document.body.classList.remove('mvedit');for(const k of['spd','adi','alt','hdgt'])document.body.classList.remove('ni-'+k);__qa.setPref&&__qa.setPref({insOff:{}})})()")
    await E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true)")
    await E("(()=>{const e=document.getElementById('pi-adi');e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:10,clientY:10}))})()");await pg.wait_for_timeout(900)
    op=await E("!document.getElementById('sh-mbtn').hidden")
    await E("document.querySelector('#sh-mbtn [data-ins=hdgt]').click()");off=await E("document.body.classList.contains('ni-hdgt')")
    await E("document.querySelector('#sh-mbtn [data-ins=hdgt]').click()")
    print('OK longPress' if op and off else 'NG longPress %s %s'%(op,off))
    # 2026-12-24 総司令「左上のパーツの大きさを調整可能に」：移動モードで右下の黄色い丸を引くと、形を保って大きくなる・覚える
    await E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);document.body.classList.add('mvedit')");await pg.wait_for_timeout(100)
    b0=await E("(()=>{const r=document.getElementById('pi-adi').getBoundingClientRect();return[r.x,r.y,r.width,r.height]})()")
    hb=await E("(()=>{const r=document.querySelector('#pi-adi>.mvrs').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2,r.width]})()")
    await pg.mouse.move(hb[0],hb[1]);await pg.mouse.down();await pg.mouse.move(hb[0]+b0[2]*0.25,hb[1]+b0[3]*0.25,steps=4);await pg.mouse.move(hb[0]+b0[2]*0.5,hb[1]+b0[3]*0.5,steps=4);await pg.mouse.up();await pg.wait_for_timeout(200)
    b1=await E("(()=>{const r=document.getElementById('pi-adi').getBoundingClientRect();return[r.x,r.y,r.width,r.height]})()")
    q=await E("__qa.pref().mvpos['pi-adi']")
    ok=hb[2]>=20 and 1.3<b1[2]/b0[2]<1.7 and abs(b1[2]/b0[2]-b1[3]/b0[3])<0.06 and abs(b1[0]-b0[0])<=3 and abs(b1[1]-b0[1])<=3 and q and q.get('w')
    print('OK resize' if ok else 'NG resize %s %s %s %s'%(b0,b1,hb,q))
    await E("document.body.classList.remove('mvedit')");hid=await E("getComputedStyle(document.querySelector('#pi-adi>.mvrs')).display")
    print('OK handleHidden' if hid=='none' else 'NG handleHidden %s'%hid)   # 移動モードでないときは丸を出さない
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
