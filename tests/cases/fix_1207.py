import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令のまとめ：横向きで MENU が画面の外に出る・位置の手動調整・過去の走行の線の重なり・WX の警戒は6時間以内・飛行機の航路を別のデータでも探す
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':812,'height':375})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));DB=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.adsbdb.com' in u:
        DB.append(u)
        if 'VJC821' in u:return await r.fulfill(body=json.dumps({'response':{'flightroute':{'callsign':'VJC821','origin':{'iata_code':'HND'},'destination':{'iata_code':'SGN'}}}}),content_type='application/json')
        return await r.fulfill(body=json.dumps({'response':'unknown callsign'}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(700);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(500)
    # ①文字が大きい端末（11 Pro など）でも、MENU・2画面・徒歩のボタンは画面の中に残る
    await E("document.querySelector('.ann .tinfo').style.fontSize='22px';__qa.annFit()");await pg.wait_for_timeout(100)
    r=await E("(()=>{const m=document.getElementById('b-menu').getBoundingClientRect();return{right:m.right,w:innerWidth,hid:document.querySelectorAll('.ann .tinfo>span.fitoff').length,clk:document.getElementById('clk').offsetWidth>0,rise:document.getElementById('t-rise').offsetWidth>0}})()")
    print('OK menuVisible' if r['right']<=r['w']+1 and r['hid']>=1 and r['clk'] else 'NG menuVisible %s'%r)
    print('OK riseKept' if r['rise'] else 'NG riseKept %s'%r)
    lm=await E("(()=>{const a=document.getElementById('a-tfc');a.click();return[a.textContent,document.getElementById('a-wake').textContent]})()");await pg.wait_for_timeout(200)
    ms=await E("document.body.innerText")
    print('OK lampJa' if lm==['飛行機','点灯'] and '飛行機：近くに飛行機' in ms else 'NG lampJa %s'%lm)
    vis="(i=>{const e=document.getElementById(i);return !!e&&e.offsetWidth>0&&!e.closest('.fitoff')})"
    await E("__qa.annFit()");L1=await E("['t-date','clk','t-rise','t-set','t-temp','t-pop','t-pres','t-hum'].map(%s)"%vis)
    await pg.set_viewport_size({'width':390,'height':844});await pg.wait_for_timeout(300);await E("document.querySelector('.ann .tinfo').style.fontSize='';__qa.annFit()")
    P1=await E("['clk','t-rise','t-set','t-temp','t-pop'].map(%s)"%vis)
    await pg.set_viewport_size({'width':1280,'height':720});await pg.wait_for_timeout(300)
    print('OK topbar' if L1[1:6]==[True]*5 and L1[6:]==[False,False] and P1==[True,False,False,True,True] else 'NG topbar %s %s'%(L1,P1))
    ov=await E("(()=>{document.querySelector('.ann .tinfo').style.fontSize='';__qa.annFit();const sp=[...document.querySelectorAll('.ann .tinfo>span')].filter(e=>e.offsetWidth>0).map(e=>e.getBoundingClientRect());let n=0;for(let i=1;i<sp.length;i++)if(sp[i].left<sp[i-1].right-0.5)n++;return n})()")
    print('OK noOverlap' if ov==0 else 'NG noOverlap %s'%ov)
    fq=await E("(()=>{const b=document.getElementById('favq');b.click();return[getComputedStyle(b).display!=='none',!document.getElementById('sh-fav').hidden,!!document.getElementById('v-ac')]})()")
    await E("document.getElementById('sh-fav').hidden=true")
    print('OK favQuick' if fq==[True,True,True] else 'NG favQuick %s'%fq)
    rt=await E("(()=>{const m=__qa.poiMap(),mk=L.marker(m.getCenter(),{icon:L.divIcon({className:'cvm',html:'<b>P</b><span>テスト</span>'})}).addTo(m);m.getContainer().style.setProperty('--cr','180deg');const r=getComputedStyle(mk.getElement().querySelector('span')).rotate+'|'+getComputedStyle(mk.getElement().querySelector('b')).rotate;m.getContainer().style.removeProperty('--cr');mk.remove();return r})()")
    fp=await E("(()=>{const m=__qa.poiMap(),mk=L.marker(m.getCenter(),{icon:L.divIcon({className:'favm',html:'<svg viewBox=\"-13 -26 26 26\"></svg><span>家</span>'})}).addTo(m);m.getContainer().style.setProperty('--cr','90deg');const sv=mk.getElement().querySelector('svg'),r=getComputedStyle(sv).rotate+'|'+getComputedStyle(sv).transformOrigin;m.getContainer().style.removeProperty('--cr');mk.remove();return r})()")
    print('OK favUpright' if fp.startswith('90deg|') and fp.endswith('px') else 'NG favUpright %s'%fp)
    print('OK labelUpright' if rt=='180deg|180deg' else 'NG labelUpright %s'%rt)
    # ②横向きの位置を手で調整（この iPhone だけに覚える）
    await E("document.querySelector('[data-adj=r][data-d=\"4\"]').click();document.querySelector('[data-adj=r][data-d=\"4\"]').click();document.querySelector('[data-adj=l][data-d=\"-4\"]').click()");await pg.wait_for_timeout(150)
    a=await E("(()=>{const c=getComputedStyle(document.getElementById('ck'));return{on:document.documentElement.classList.contains('adjL'),right:c.right,left:c.left,ls:localStorage.getItem('cnAdj'),lbl:document.getElementById('adj-r').textContent}})()")
    print('OK adjust' if a['on'] and a['right']=='8px' and a['left']=='-4px' and '"r":8' in (a['ls'] or '') and a['lbl']=='+8' else 'NG adjust %s'%a)
    await E("document.getElementById('adj-0').click()");await pg.wait_for_timeout(100)
    print('OK adjReset' if not await E("document.documentElement.classList.contains('adjL')") else 'NG adjReset')
    # ③同じ道を何度も通った線は1本にまとめる（新しい走行を残す）
    d=await E("""(()=>{const P=[];for(let i=0;i<40;i++)P.push([35.70+i*1e-4,139.98]);const A=[];for(let k=0;k<20;k++)A.push({e:Date.now()-k*86400000,w:false,p:P.map(q=>[q[0]+(k%3)*2e-6,q[1]])});
      A.push({e:Date.now()-5*86400000,w:false,p:[[35.70,139.99],[35.701,139.99],[35.702,139.99]]});const o=__qa.pastDedup(A);return{n:o.length,newest:o[0].e===A[0].e,pts:o.reduce((s,t)=>s+t.p.length,0)}})()""")
    print('OK pastDedup' if d['n']==2 and d['newest'] and d['pts']<=46 else 'NG pastDedup %s'%d)
    # ④WX TREND：警戒・注意はこれから6時間以内だけ（日誌で過去の日を見るときは全部）
    w=await E("[__qa.wInT(10,9,false),__qa.wInT(10,10,false),__qa.wInT(10,16,false),__qa.wInT(10,17,false),__qa.wInT(0,30,true)]")
    print('OK wx6h' if w==[False,True,True,False,True] else 'NG wx6h %s'%w)
    # ⑤飛行機：adsb.lol に航路の無い便を adsbdb でも探す
    await E("__qa.acRtSet('VJC821',{t:Date.now(),s:'',ok:true});__qa.acRtSet('XXX999',{t:Date.now(),s:'',ok:true});__qa.acListSet([{id:'a',cs:'VJC821',lat:35.6,lon:139.9},{id:'b',cs:'XXX999',lat:35.6,lon:139.9}])")
    await E("__qa.acRoutes2()");await pg.wait_for_timeout(400)
    rt=await E("[__qa.acRtGet('VJC821').s,__qa.acRtGet('XXX999').s]")
    print('OK acRoute2' if rt==['HND-SGN',''] and len(DB)==2 else 'NG acRoute2 %s %s'%(rt,DB))
    await E("__qa.acRoutes2()");await pg.wait_for_timeout(200)
    print('OK acNoRepeat' if len(DB)==2 else 'NG acNoRepeat %s'%DB)
    # ⑥飛行機のコーナーを「空」に分ける（ほかのタブは今のまま）
    sk=await E("(()=>{document.querySelector('.tabs [data-pg=sky]').click();const p=document.querySelector('.pg[data-p=sky]');return{on:p.classList.contains('on'),ac:!!p.querySelector('[data-wx=ac]'),acv:!!p.querySelector('#b-acv'),run:!!document.querySelector('.pg[data-p=run] [data-wx=ac],.pg[data-p=run] #b-acv'),tabs:[...document.querySelectorAll('.tabs button:not([data-pg^=u])')].map(b=>b.textContent).join(',')}})()")
    print('OK skyTab' if sk['on'] and sk['ac'] and sk['acv'] and not sk['run'] and sk['tabs']=='クルマ,徒歩,電車,空,重ねる,地図,天気,走行,設定' else 'NG skyTab %s'%sk)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
