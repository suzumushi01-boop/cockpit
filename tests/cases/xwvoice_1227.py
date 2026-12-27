import os,asyncio
# 2026-12-27 総司令「🚸 運転中の声の登録を、もっと簡単に」（呼びかけなし・話し始めの2秒前・取り消し・登録済み・一時停止・誤登録しない）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    r=await E("""(async()=>{const s=__qa.stQ,P=__qa.pref();P.vc='常時';s.gps=true;s.lat=35.7010;s.lon=139.98;s.trk=0;s.spd=30;const said=[];speechSynthesis.speak=u=>{if(u&&u.text)said.push(u.text)};
     const X=__qa.xwuQ,F=__qa.xwFixQ();F.length=0;const now=Date.now();for(let k=0;k<10;k++)F.push({la:35.7000+k*0.0001,lo:139.98,t:now-9000+k*1000,h:0});
     const R={};const n=()=>X().filter(u=>!u.m).length;const n0=n();window.__sayUntil=0;
     __qa.onVoice(['横断歩道'],false);R.alone=n()-n0;
     __qa.onVoice(['ここ寒いね'],false);__qa.onVoice(['次の交差点を右'],false);R.talk=n()-n0;
     window.__sayUntil=Date.now()+5000;__qa.onVoice(['ここ横断歩道'],false);R.self=n()-n0;window.__sayUntil=0;
     window.__vSpeechAt=Date.now()-1000;said.length=0;window.__sayUntil=0;__qa.onVoice(['ここ横断歩道'],false);R.reg=n()-n0;const u=X()[X().length-1];R.lat=u.lat;R.said1=said.slice();
     said.length=0;window.__sayUntil=0;__qa.onVoice(['横断歩道登録'],false);R.dup=n()-n0;R.said2=said.slice();
     said.length=0;window.__sayUntil=0;__qa.onVoice(['取り消し'],false);R.undo=n()-n0;R.said3=said.slice();
     window.__sayUntil=0;__qa.onVoice(['取り消し'],false);R.undo2=n()-n0;
     P.vc='タップ';window.__sayUntil=0;__qa.onVoice(['ここ横断歩道'],false);R.tap=n()-n0;P.vc='常時';
     for(let k=0;k<10;k++)F.push({la:35.71,lo:139.99+k*0.0001,t:Date.now()-9000+k*1000,h:90});s.lat=35.71;s.lon=139.9912;s.trk=90;
     window.__vSpeechAt=0;said.length=0;window.__sayUntil=0;__qa.onVoice(['ここ一時停止'],false);const st1=X()[X().length-1];R.stop={s:st1.s,h:st1.h};R.said4=said.slice();
     return R})()""")
    w=await E("""(async()=>{const s=__qa.stQ,X=__qa.xwuQ(),u=X[X.length-1];const said=[];speechSynthesis.speak=x=>{if(x&&x.text)said.push(x.text)};
     const k=Math.cos(u.lat*Math.PI/180)*111320;s.lat=u.lat;s.lon=u.lon-80/k;s.trk=90;s.spd=30;s.gps=true;__qa.pref().walk=false;__qa.pref().train=false;
     const a=__qa.xwCheck(Date.now()+60000);const t1=document.getElementById('xwarn').textContent;
     s.lon=u.lon+80/k;s.trk=270;const b=__qa.xwCheck(Date.now()+400000);return{a,t1,b,said}})()""")
    ok=(r['alone']==0 and r['talk']==0 and r['self']==0 and r['reg']==1 and abs(r['lat']-35.7006)<0.00011 and r['said1']==['登録しました'] and r['dup']==1 and r['said2']==['登録済みです']
        and r['undo']==0 and r['said3']==['取り消しました'] and r['undo2']==0 and r['tap']==0 and r['stop']=={'s':1,'h':90} and r['said4']==['登録しました'])
    print('OK voiceReg' if ok else 'NG voiceReg %s'%r)
    print('OK stopWarn' if w['a'] and '一時停止' in w['t1'] and not w['b'] and any('一時停止です' in x for x in w['said']) else 'NG stopWarn %s'%w)
    # 12/28 総司令「🛑だけの ON/OFF」「長押しに🛑を消す」
    z=await E("""(async()=>{const s=__qa.stQ,X=__qa.xwuQ(),u=X.filter(x=>x.s).pop();const k=Math.cos(u.lat*Math.PI/180)*111320;s.lat=u.lat;s.lon=u.lon-80/k;s.trk=90;s.spd=30;s.gps=true;
     const P=__qa.pref();P.lc=true;document.getElementById('b-stp').click();const off=!__qa.stpOn(),a=__qa.xwCheck(Date.now()+900000);document.getElementById('b-stp').click();const on=__qa.stpOn(),lcStill=P.lc!==false;
     const b=__qa.xwCheck(Date.now()+1300000);return{off,a,on,b,lcStill,near:!!__qa.stpNear(u.lat,u.lon)}})()""")
    print('OK stopToggle' if z['off'] and z['a'] in (None,False) and z['on'] and z['b'] and z['lcStill'] and z['near'] else 'NG stopToggle %s'%z)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
