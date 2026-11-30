import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 総司令の指定（2026-11-30）：止まったは GPS の速度が0km/hで「Stopped」（加速度の静かさでは言わない）、動き出しは加速度で早く「Moved」。同じ言葉は10秒以内に繰り返さない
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
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({spc:true,accMode:'mid',amode:'voice'}));window.__mvLog=[]")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate;W=pg.wait_for_timeout
    await E("window.__v=0;setInterval(()=>__qa.setSt({gps:true,demo:false,spd:__v}),40)")   # 端末のGPSの代わり（実機の位置は使わない）
    log=lambda:E("__mvLog.map(x=>x[0])")
    spd=lambda v:E("window.__v=%s;__qa.setSt({gps:true,spd:%s})"%(v,v))
    async def until(js,ms=6000):   # 負荷が高くても待てるように、状態がそろうまで待つ
      for _ in range(ms//100):
        if await E(js):return True
        await W(100)
      return False
    async def shake(m,ms):
      for _ in range(ms//50):await E("__qa.accTick(%s)"%m);await W(50)
    await spd(30);await until("__qa.mvState()==='move'")   # 走っている
    await spd(3);await shake(0.02,1500);print('OK noStopByAccel' if await log()==[] else 'NG noStopByAccel %s'%await log())   # 静かでも、まだ0km/hではない
    await spd(0);await until("__qa.mvState()==='stop'");await W(200);L=await log();print('OK stoppedByGps' if L==['Stopped'] and await E("__qa.mvState()")=='stop' else 'NG stoppedByGps %s'%L)
    await shake(2.0,600);L=await log();print('OK movedByAccel' if L==['Stopped','Moved'] else 'NG movedByAccel %s'%L)   # 速度はまだ0のまま：加速度で先に言う
    await spd(20);await until("__qa.mvState()==='move'");await spd(0);await until("__qa.mvState()==='stop'");await W(200);L=await log();print('OK noRepeat10s' if L==['Stopped','Moved'] and await E("__qa.mvState()")=='stop' else 'NG noRepeat10s %s'%L)   # 10秒以内なので2回目の Stopped は言わない
    await E("for(const k in __qa){};window.__mvLog=[]");await E("Date.now=(n=>()=>n()+11000)(Date.now)")   # 10秒たったことにする
    await spd(25);await until("__qa.mvState()==='move'");await spd(0);await until("__qa.mvState()==='stop'");await W(200);L=await log();print('OK after10s' if L==['Moved','Stopped'] else 'NG after10s %s'%L)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
