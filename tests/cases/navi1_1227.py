import os,asyncio
# 2026-12-27 総司令「NAVITIMEのUIに寄せて」：丸いMENU・レイヤーを1回で（色は今のまま）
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
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("document.getElementById('b-layq').click()");await pg.wait_for_timeout(100)
    L=await E("(()=>({open:!document.getElementById('layq-pop').hidden,n:document.querySelectorAll('#layq-pop .lq').length,rain:(document.querySelector('#layq-pop .lq[data-lq=\"0\"]')||{}).className}))()")
    await E("document.querySelector('#layq-pop .lq[data-lq=\"0\"]').click()");await pg.wait_for_timeout(150)
    r2=await E("document.querySelector('#layq-pop .lq[data-lq=\"0\"]').className");rb=await E("document.querySelector('[data-wx=rain]').classList.contains('on')")
    print('OK layerPop' if L['open'] and L['n']>=15 and (('on' in r2)!=('on' in L['rain'])) and rb==('on' in r2) else 'NG layerPop %s %s %s'%(L,r2,rb))
    await E("document.getElementById('layq-x').click()")
    await E("document.getElementById('b-rmenu').click()");await pg.wait_for_timeout(100)
    m=await E("(()=>({open:!document.getElementById('rmenu').hidden,n:document.querySelectorAll('#rring .ri').length}))()")
    await E("document.querySelector('#rring [data-rm=fav]').click()");await pg.wait_for_timeout(200)
    f=await E("[document.getElementById('rmenu').hidden,document.getElementById('sh-fav').hidden]")
    await E("document.getElementById('sh-fav').hidden=true;document.getElementById('b-rmenu').click();document.querySelector('#rring [data-rm=q]').click()");await pg.wait_for_timeout(200)
    q=await E("[document.getElementById('sh-dest').hidden,document.activeElement&&document.activeElement.id]")
    print('OK roundMenu' if m['open'] and m['n']==8 and f==[True,False] and q==[False,'d-q'] else 'NG roundMenu %s %s %s'%(m,f,q))
    await E("document.getElementById('sh-dest').hidden=true;document.getElementById('b-rmenu').click()");await pg.wait_for_timeout(200);await pg.screenshot(path='/tmp/w/rmenu.png')
    await E("document.getElementById('rmenu').hidden=true;const s=__qa.stQ;s.gps=true;s.spd=40;document.getElementById('b-rmenu').click()")
    d=await E("(()=>{const m=document.getElementById('rmenu');return{drive:m.classList.contains('drive'),ring:getComputedStyle(document.getElementById('rring')).display,btn:[...m.querySelectorAll('.rdrv button')].filter(b=>!b.hidden).map(b=>b.textContent)}})()")
    await pg.screenshot(path='/tmp/w/rmdrive.png')
    print('OK driveLimited' if d['drive'] and d['ring']=='none' and any('声' in x for x in d['btn']) and not any('中止' in x for x in d['btn']) else 'NG driveLimited %s'%d)
    # 12/27 縦画面で左右のキーが丸に重なっていた
    await pg.set_viewport_size({'width':390,'height':844});await pg.wait_for_timeout(300)
    ov=await E("""(()=>{const s=__qa.stQ;s.spd=0;const m=document.getElementById('rmenu');m.hidden=true;document.getElementById('b-rmenu').click();const r=document.getElementById('rring').getBoundingClientRect();let bad=[];
     m.querySelectorAll('.rside button').forEach(b=>{const q=b.getBoundingClientRect();if(q.bottom>r.top+2&&q.top<r.bottom-2&&q.right>r.left&&q.left<r.right)bad.push(b.textContent);if(q.left<0||q.right>innerWidth||q.top<0||q.bottom>innerHeight)bad.push('out:'+b.textContent)});return bad})()""")
    await pg.screenshot(path='/tmp/w/rmport.png')
    await E("document.getElementById('rmenu').hidden=true")
    await pg.set_viewport_size({'width':844,'height':390});await pg.wait_for_timeout(300)
    print('OK portraitSide' if not ov else 'NG portraitSide %s'%ov)
    # 12/27 総司令「助手席用に正規に動くようにする仕掛けも必要」
    q=await E("""(async()=>{const s=__qa.stQ;s.gps=true;s.spd=40;const m=document.getElementById('rmenu');m.hidden=true;document.getElementById('b-rmenu').click();const a=m.classList.contains('drive');
     m.querySelector('[data-rm=psg]').click();const qv=!document.getElementById('rmd-psgq').hidden,stillDrive=m.classList.contains('drive');
     m.querySelector('[data-rm=psgok]').click();const b=!m.classList.contains('drive'),chip=!document.getElementById('rm-psg').hidden,t=document.getElementById('rm-psgt').textContent;
     m.querySelector('[data-rm=psgend]').click();const c=m.classList.contains('drive');m.hidden=true;return{a,qv,stillDrive,b,chip,t,c,on:__qa.psgOn()}})()""")
    await pg.screenshot(path='/tmp/w/psg.png')
    print('OK passenger' if q['a'] and q['qv'] and q['stillDrive'] and q['b'] and q['chip'] and q['t']=='残り30分' and q['c'] and not q['on'] else 'NG passenger %s'%q)
    # 12/27 総司令「自宅に、のボタンを押すと音声ボタンを押した状態になる」→ ボタンのときは聞き取りを始めない
    h=await E("""(async()=>{window.__rcN=0;const R=function(){this.start=()=>{window.__rcN++};this.stop=()=>{};this.abort=()=>{}};window.SpeechRecognition=window.webkitSpeechRecognition=R;
     const s=__qa.stQ;s.spd=0;const F=__qa.favsQ();F.push({id:'hm',name:'わが家',lat:35.70,lon:139.99,cat:0});const said=[];const o=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{if(u&&u.text)said.push(u.text)};
     __qa.rmGo('addr');await new Promise(r=>setTimeout(r,2500));return{n:window.__rcN,said}})()""")
    print('OK homeNoListen' if h['n']==0 and any('自宅へ案内' in x for x in h['said']) and not any('いいですか' in x for x in h['said']) else 'NG homeNoListen %s'%h)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
