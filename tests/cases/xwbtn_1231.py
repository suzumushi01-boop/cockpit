import os,asyncio
# 2026-12-31 総司令「信号のない横断歩道・一時停止の登録やキャンセルはかなり使うので、運転中の操作性を向上させたボタンを。音声対応も」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    G="(la,lo,sp,h)=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:la,longitude:lo,accuracy:5,altitude:5,speed:sp/3.6,heading:h}})"
    await E(f"({G})(35.6000,139.9000,30,0)")
    lab=lambda i:f"document.getElementById('{i}').textContent"
    a=await E(f"(()=>{{const n0=__qa.xwu().length;document.getElementById('b-xwq').click();const n1=__qa.xwu().length;return[n1-n0,{lab('b-xwq')}]}})()")
    b1=await E(f"(()=>{{document.getElementById('b-xwq').click();return[__qa.xwu().filter(u=>!u.s).length,{lab('b-xwq')}]}})()")
    print('OK tapRegUndo' if a[0]==1 and '取消' in a[1] and b1[0]==0 else 'NG tapRegUndo %s %s'%(a,b1))
    # 🛑 登録 → 10秒後は「消す」 → 押すと消す → 「戻す」で戻る
    await E("document.getElementById('b-stq').click();__qa.vqLastQ().t-=11000;document.getElementById('b-stq').dataset.k=''")
    await pg.wait_for_timeout(1200)
    c=await E(f"[{lab('b-stq')},__qa.xwu().filter(u=>u.s).length]")
    await E(f"(()=>{{({G})(35.6000,139.9000,30,0);document.getElementById('b-stq').click()}})()")
    d=await E(f"[{lab('b-stq')},__qa.xwu().filter(u=>u.s).length]")
    await E(f"(()=>{{({G})(35.6000,139.9000,30,0);document.getElementById('b-stq').click()}})()")
    e=await E("__qa.xwu().filter(u=>u.s).length")
    print('OK delRestore' if '消す' in c[0] and c[1]==1 and '戻す' in d[0] and d[1]==0 and e==1 else 'NG delRestore %s %s %s'%(c,d,e))
    # 声：「この一時停止を消して」→ 消える／「取り消し」で戻る
    await E("__qa.vqLastQ()&&(__qa.vqLastQ().t-=11000);__qa.pref().vc='常時'")
    v=await E(f"(()=>{{({G})(35.6000,139.9000,30,0);"+"__qa.vQuickQ(['この一時停止を消して'],false);const a=__qa.xwu().filter(u=>u.s).length;__qa.vQuickQ(['取り消し'],false);const b=__qa.xwu().filter(u=>u.s).length;return[a,b]})()")
    w=await E(f"(()=>{{({G})(35.6000,139.9000,30,0);"+"__qa.vqLastQ()&&(__qa.vqLastQ().t-=11000);__qa.vQuickQ(['ここ横断歩道'],false);const a=__qa.xwu().filter(u=>!u.s).length;__qa.vqLastQ().t-=11000;__qa.vQuickQ(['横断歩道なかった'],false);return[a,__qa.xwu().filter(u=>!u.s).length]})()")
    print('OK voice' if v==[0,1] and w==[1,0] else 'NG voice %s %s'%(v,w))
    r=await E("(()=>{const x=document.getElementById('b-xwq').getBoundingClientRect(),y=document.getElementById('b-stq').getBoundingClientRect();return[x.width>=60,y.width>=60,x.right>innerWidth/2,!(x.bottom>y.top+2&&x.top<y.bottom-2)]})()")
    print('OK bigRight' if all(r) else 'NG bigRight %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
