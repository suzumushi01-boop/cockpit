import os,asyncio
# 2027-01-01 総司令「横断歩道や一時停止みたいに、車線も自分で記録」：声の聞き取り・記録どおりに案内・ここは言わない・右折レーンありで右折待ちの注意を消す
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
    v=await E("""(()=>{const s=__qa.stQ;s.gps=true;s.lat=35.70;s.lon=139.98;s.trk=0;__qa.lnuClr();const r=[];for(const t of ['右折レーンなし','右折レーンがある','車線が減る','ここは車線の案内いらない']){__qa.lnuVoiceQ([t]);r.push(__qa.lnuQ().slice(-1)[0].k)}const n=__qa.lnuQ().length;__qa.lnuVoiceQ(['この車線の記録を消して']);return[r,n,__qa.lnuQ().length]})()""")
    print('OK voice' if v[0]==['nrl','rl','drop','mute'] and v[1]==4 and v[2]==3 else 'NG voice %s'%v)
    run="""(W=>{const s=__qa.stQ;s.gps=true;s.lat=35.70;s.lon=139.98;s.trk=0;s.hdg=0;s.raw=null;const R=__qa.RIQ();R.said={};__qa.pref().rinfo={addr:true,road:true,lane:true};__qa.sigSetQ(W.sig||[]);__qa.lnuClr();(W.u||[]).forEach(u=>__qa.lnuAddQ(u[0],{la:35.70+u[1],lo:139.98,h:u[2]}));
     const g=(a,b,dx)=>[[35.70+a,139.98+(dx||0)],[35.70+b,139.98+(dx||0)]];R.ways=W.w.map((x,i)=>({id:i+1,t:x[0],g:g(x[1],x[2],x[3])}));__qa.riNow();return R.lane.join(' / ')})"""
    base="[{name:'Z',highway:'secondary',lanes:'2'},-0.001,0.004]"
    a=await E(run+"({w:["+base+"],u:[['drop',0.002,0]]})")
    a2=await E(run+"({w:["+base+"],u:[['drop',0.002,180]]})")
    print('OK record' if '車線減少（記録）' in a and '記録' not in a2 else 'NG record %s | %s'%(a,a2))
    sig="[{la:35.7023,lo:139.98,ped:false}]"
    m1=await E(run+"({sig:"+sig+",w:["+base+"],u:[['rl',0.0023,0]]})")
    m2=await E(run+"({sig:"+sig+",w:["+base+"],u:[['mute',0.0023,0]]})")
    m3=await E(run+"({w:["+base+"],u:[['nrl',0.002,0]]})")
    print('OK muteRl' if '右折レーンなし' not in m1 and '右折レーンなし' not in m2 and '右折レーンなし' in m3 else 'NG muteRl %s | %s | %s'%(m1,m2,m3))
    ui=await E("(()=>{document.getElementById('b-lnu').click();return !document.getElementById('sh-lnu').hidden&&document.querySelectorAll('#sh-lnu [data-lnk]').length===5})()")
    print('OK ui' if ui else 'NG ui')
    sy=await E("""(()=>{__qa.lnuClr();const a=__qa.lnuAddQ('merge',{la:35.71,lo:139.99,h:90});const mine=a.id;
      const m=__qa.lnuMergeQ([{id:111,la:35.72,lo:139.98,h:0,k:'drop',t:1},{id:222,la:35.73,lo:139.98,h:0,k:'rl',t:1}],{'222':Date.now()});const ids=m.map(u=>u.id).sort();
      const ap=__qa.lnuApplyQ({lnu:[{id:333,la:35.74,lo:139.98,h:0,k:'nrl',t:1},{id:444,la:35.74,lo:139.98,h:0,k:'bogus',t:1}],tomb:{lnu:{[mine]:Date.now()}}});
      return[ids.includes(111),!ids.includes(222),ids.includes(mine),ap.includes(333),!ap.includes(444),!ap.includes(mine)]})()""")
    print('OK sync' if all(sy) else 'NG sync %s'%sy)
    mg=await E("(()=>{__qa.lnuClr();__qa.lnuVoiceQ(['ここ合流']);return __qa.lnuQ().slice(-1)[0].k})()")
    print('OK merge' if mg=='merge' else 'NG merge %s'%mg)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
