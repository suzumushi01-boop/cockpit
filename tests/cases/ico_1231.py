import os,asyncio
# 2026-12-31 総司令「地図の上のショートカットアイコンを大小各々で、表示・非表示をメニューのレイヤーみたいに選べるように。設定は各機体ごとに記憶・やりとり」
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
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("(()=>{const w=document.getElementById('mwrap');if(getComputedStyle(w).display==='none'||w.hidden)document.getElementById('b-lay2').click()})()");await pg.wait_for_timeout(500)
    o=await E("[...document.querySelectorAll('.pg[data-p] button')].map(b=>b.id)")
    print('OK inMenu' if 'b-ico' in o else 'NG inMenu')
    await E("document.getElementById('b-ico').click()");await pg.wait_for_timeout(200)
    n=await E("[!document.getElementById('sh-ico').hidden,document.querySelectorAll('#ico-grid [data-ico]').length]")
    # 大地図の 🧭 を隠す → 大地図の🧭だけ消え、小地図の🧭は残る
    r=await E("""(()=>{document.querySelector('#ico-tab [data-it=big]').click();document.querySelector('#ico-grid [data-ico="b-ori"]').click();const a=getComputedStyle(document.getElementById('b-ori')).display,m=getComputedStyle(document.getElementById('b-orim')).display;return[a,m!=='none',JSON.stringify(__qa.pref().icoOff)]})()""")
    print('OK perMap' if n[0] and n[1]>=10 and r[0]=='none' and r[1] and 'b-ori' in r[2] else 'NG perMap %s %s'%(n,r))
    q=await E("""(()=>{document.querySelector('#ico-tab [data-it=mini]').click();document.getElementById('ico-min').click();const z=getComputedStyle(document.getElementById('zbx-mini')).display,s=getComputedStyle(document.getElementById('b-satm')).display;document.getElementById('ico-all').click();const s2=getComputedStyle(document.getElementById('b-satm')).display;return[z!=='none',s,s2!=='none']})()""")
    print('OK minAll' if q==[True,'none',True] else 'NG minAll %s'%q)
    # 12/31「閉じるのボタンがいつも見えるように」：画面が開いている間は右下に ✕ 閉じる
    await pg.wait_for_timeout(600)
    f=await E("(()=>{const f=document.getElementById('sh-fab');const v=!f.hidden,r=f.getBoundingClientRect();f.click();return[v,r.bottom<=innerHeight,r.right<=innerWidth,document.getElementById('sh-ico').hidden]})()")
    print('OK fab' if f==[True,True,True,True] else 'NG fab %s'%f)
    # 12/31「地図のスクロールやボタンを移動させる時に地図全体が指についてくる」：地図やマークの上の指の動きでページ全体が動かない（touchmove を止める）・設定の画面の中はスクロールできる
    d=await E("""(()=>{const mk=(el)=>{const t=new Touch({identifier:1,target:el,clientX:100,clientY:300});const ev=new TouchEvent('touchmove',{touches:[t],targetTouches:[t],changedTouches:[t],cancelable:true,bubbles:true});el.dispatchEvent(ev);return ev.defaultPrevented};
      const a=mk(document.getElementById('mv-big'));document.getElementById('b-set').click();const sh=document.querySelector('#sh-set .shin')||[...document.querySelectorAll('.sheet:not([hidden]) .shin')][0];const inner=sh&&sh.querySelector('p,h3,label');const b=inner?mk(inner):'none';return[a,b,sh?sh.scrollHeight>sh.clientHeight:null]})()""")
    print('OK noPageDrag' if d[0] is True and (d[1] is False or d[2] is False) else 'NG noPageDrag %s'%d)
    # 12/31 04:05「表示非表示にしたいのは黄色（🚧で点線）になるアイコンたち」：一覧は .mvok と同じ・計器のタブもある
    m=await E("""(()=>{document.getElementById('b-ico').click();const ids=k=>{document.querySelector('#ico-tab [data-it='+k+']').click();return[...document.querySelectorAll('#ico-grid [data-ico]')].map(b=>b.dataset.ico).sort().join(',')};
      const nd=document.getElementById('navc').parentElement,mw=document.getElementById('mwrap');const mv=r=>[...r.querySelectorAll('.mvok')].map(e=>e.id).filter(Boolean).sort().join(',');
      const inst=[...document.querySelectorAll('.mvok')].filter(e=>!nd.contains(e)&&!mw.contains(e)).map(e=>e.id).filter(Boolean).sort().join(',');
      const r=[ids('big')===mv(nd),ids('mini')===mv(mw)&&mv(mw).split(',').length===mv(nd).split(',').length,ids('inst')===inst&&inst.length>0];document.querySelector('#ico-grid [data-ico="pi-adi"]').click();r.push(getComputedStyle(document.getElementById('pi-adi')).display);document.getElementById('ico-all').click();return r})()""")
    print('OK sameAsYellow' if m==[True,True,True,'none'] else 'NG sameAsYellow %s'%m)
    # 12/31 04:09「右下の閉じるを押しても無反応」：指が少し動いただけ（12px未満）では touchmove を止めない（止めると iPhone が押したのを取り消す）
    k=await E("""(()=>{const el=document.getElementById('b-xwq');const T=(x,y)=>new Touch({identifier:1,target:el,clientX:x,clientY:y});el.dispatchEvent(new TouchEvent('touchstart',{touches:[T(100,100)],changedTouches:[T(100,100)],bubbles:true,cancelable:true}));
      const m1=new TouchEvent('touchmove',{touches:[T(103,102)],changedTouches:[T(103,102)],bubbles:true,cancelable:true});el.dispatchEvent(m1);const m2=new TouchEvent('touchmove',{touches:[T(140,100)],changedTouches:[T(140,100)],bubbles:true,cancelable:true});el.dispatchEvent(m2);return[m1.defaultPrevented,m2.defaultPrevented]})()""")
    print('OK tapNotCancelled' if k==[False,True] else 'NG tapNotCancelled %s'%k)
    # 12/31 07:08「大地図も小地図も同じ数のマークを」：小地図の写し（-m）は元と同じ働き・🧩で出せる／07:09「丸いメニューから簡単に」
    c=await E("""(()=>{__qa.icoSet('mini','b-xwq-m',false);const c=document.getElementById('b-xwq-m');const vis=getComputedStyle(c).display!=='none';const w=document.getElementById('mwrap').getBoundingClientRect(),r=c.getBoundingClientRect();
      const n0=__qa.xwu().length;__qa.stQ.gps=true;__qa.stQ.lat=35.6;__qa.stQ.lon=139.9;c.click();const n1=__qa.xwu().length;document.getElementById('b-rmenu').click();const it=document.querySelector('#rmenu [data-rm=ico]');it&&it.click();return[vis,r.left>=w.left-1&&r.right<=w.right+1,n1-n0,!!it,!document.getElementById('sh-ico').hidden]})()""")
    print('OK miniClone' if c[0] and c[1] and c[2] in (1,-1) and c[3] and c[4] else 'NG miniClone %s'%c)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
