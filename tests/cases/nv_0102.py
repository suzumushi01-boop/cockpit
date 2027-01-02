import os,asyncio
# 2027-01-02 総司令「ナビタイムのように分かりやすく。今の機能はそのまま。丸いメニューから全機能」：かんたん画面（右／下のバー、記録、モード、すべての機能）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    for vw,vh,nm in [(844,390,'land'),(390,844,'port')]:
      pg=await (await b.new_context(viewport={'width':vw,'height':vh})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
      await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
      await E("__qa.nvQ()");await pg.wait_for_timeout(500)
      v=await E("""(()=>{const vis=id=>{const e=document.getElementById(id);if(!e)return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).display!=='none'};
        return[document.body.classList.contains('nv'),vis('nvbar'),vis('nv-srch'),vis('nv-loc'),vis('nv-zm'),!vis('b-rmenu'),document.querySelector('.bar').getBoundingClientRect().height===0]})()""")
      print(('OK shell '+nm) if all(v) else 'NG shell %s %s'%(nm,v))
      if nm=='port':
        ov=await E("(()=>{const a=document.getElementById('nd').getBoundingClientRect(),b=document.getElementById('nvbar').getBoundingClientRect();return a.bottom<=b.top+1})()")
        print('OK noOverlap' if ov else 'NG noOverlap')
      await pg.screenshot(path='/tmp/nv_%s.png'%nm)
      r=await E("""(()=>{const s=__qa.stQ;s.gps=true;s.lat=35.70;s.lon=139.98;s.trk=0;s.hdg=0;__qa.lnuClr();const x0=__qa.xwuQ().length;
        document.querySelector('#nvbar [data-nv=rec]').click();const open=!document.getElementById('nv-rec').hidden;
        document.querySelector('[data-nvr=xw]').click();const x1=__qa.xwuQ().length;const closed=document.getElementById('nv-rec').hidden;
        document.querySelector('[data-nvr=nrl]').click();document.querySelector('[data-nvr=rl]').click();const k=__qa.lnuQ().map(u=>u.k).join(',');
        document.querySelector('[data-nvd=nrl]').click();const k2=__qa.lnuQ().map(u=>u.k).join(',');
        document.querySelector('[data-nvd=xw]').click();const x2=__qa.xwuQ().length;
        return[open,x1===x0+1,closed,k,k2,x2===x0]})()""")
      print(('OK rec '+nm) if r[0] and r[1] and r[2] and r[3]=='nrl,rl' and r[4]=='rl' and r[5] else 'NG rec %s %s'%(nm,r))
      a=await E("""(()=>{document.querySelector('#nvbar [data-nv=all]').click();const n=document.querySelectorAll('#nv-allb [data-nva]').length;const sh=!document.getElementById('nv-all').hidden;
        document.querySelector('#nv-allb [data-nva="#b-dest"]').click();const dest=!document.getElementById('sh-dest').hidden;document.getElementById('sh-dest').hidden=true;return[n,sh,dest]})()""")
      print(('OK all '+nm) if a[0]>60 and a[1] and a[2] else 'NG all %s %s'%(nm,a))
      d=await E("""(()=>{document.getElementById('nv-lay').click();const o=!document.getElementById('nv-disp').hidden;const nc=document.querySelectorAll('#nv-dispb [data-nvps]').length;
        document.querySelector('#nv-dispb [data-nvps=cvs]').click();const p1=__qa.pref().poi.on&&__qa.pref().poi.sub.cvs;
        document.querySelector('#nv-dispb [data-nvtr="3"]').click();
        const b=[...document.querySelectorAll('#nv-dispb [data-nvbs]')].map(x=>x.dataset.nvbs).find(n=>n==='淡色');document.querySelector('#nv-dispb [data-nvbs="'+b+'"]').click();
        document.querySelector('#nv-dispb [data-nvcm="夜"]').click();const ac=document.querySelector('#nv-dispb [data-nvmo]');const nmo=document.querySelectorAll('#nv-dispb [data-nvmo]').length;
        return[o,nc>20,p1,nmo>=10]})()""")
      await pg.wait_for_timeout(300)
      d2=await E("""(()=>{const c=__qa.pref();return[!!document.querySelector('#nv-dispb [data-nvtr="3"].on'),!!document.querySelector('#nv-dispb [data-nvbs="淡色"].on'),!!document.querySelector('#nv-dispb [data-nvcm="夜"].on'),!!document.querySelector('#nv-dispb [data-nvps=cvs].on')]})()""")
      await E("document.querySelector('#nv-disp [data-nvx]').click()")
      print(('OK disp '+nm) if all(d) and all(d2) else 'NG disp %s %s %s'%(nm,d,d2))
      bt=await E("""(()=>{document.querySelector('#nvbar [data-nv=all]').click();document.querySelector('[data-nvc=btn]').click();const o=!document.getElementById('nv-btn').hidden;
        const vis=id=>{const e=document.getElementById(id);return !!e&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'};
        document.querySelector('[data-nvbt=nv-srch]').click();const h1=!vis('nv-srch');document.querySelector('[data-nvbt=b-xwq]').click();const x1=vis('b-xwq');
        document.querySelector('[data-nvbt=nv-srch]').click();const h2=vis('nv-srch');document.querySelector('[data-nvbt=b-xwq]').click();
        document.querySelector('[data-nvbm]').click();const mv=document.body.classList.contains('nvmv');return[o,h1,x1,h2,mv]})()""")
      bb=await pg.evaluate("(()=>{const r=document.getElementById('nv-loc').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()")
      await pg.mouse.move(bb[0],bb[1]);await pg.mouse.down();await pg.mouse.move(bb[0]-60,bb[1]-80,steps=5);await pg.mouse.up()
      await E("document.getElementById('nvmv-ok').click()")
      mv2=await E("(()=>{const P=(__qa.pref().nvPos||{});const k=Object.keys(P)[0];return [!!k&&!!P[k]['nv-loc'],document.getElementById('nv-loc').style.left!=='' ,!document.body.classList.contains('nvmv')]})()")
      print(('OK btn '+nm) if all(bt) and all(mv2) else 'NG btn %s %s %s'%(nm,bt,mv2))
      vo=await E("""(()=>{const r=[];const V=x=>__qa.nvVoiceQ(x);
        r.push(V('地図の表示を開いて')&&!document.getElementById('nv-disp').hidden);r.push(V('閉じて')&&document.getElementById('nv-disp').hidden);
        r.push(V('道の記録')&&!document.getElementById('nv-rec').hidden);V('閉じて');
        r.push(V('検索ボタンを隠して')&&__qa.pref().nvHide['nv-srch']===true);r.push(V('検索ボタンを出して')&&__qa.pref().nvHide['nv-srch']===false);
        r.push(V('住所を隠して')&&document.getElementById('rinfo').classList.contains('nvhid'));V('住所を出して');
        r.push(V('電車モードにして')&&document.body.classList.contains('m-train'));V('クルマモード');
        r.push(V('そのほか')&&!document.getElementById('nv-all').hidden);V('閉じて');return r})()""")
      print(('OK voice '+nm) if all(vo) else 'NG voice %s %s'%(nm,vo))
      cu=await E("""(()=>{document.querySelector('#nvbar [data-nv=all]').click();document.querySelector('[data-nvc=btn]').click();
        document.querySelector('[data-nvth=dark]').click();const dk=getComputedStyle(document.body).getPropertyValue('--nvbg').trim();
        document.querySelector('[data-nvth=light]').click();const lt=getComputedStyle(document.body).getPropertyValue('--nvbg').trim();
        document.getElementById('nv-eye').click();const bare=document.body.classList.contains('nvbare')&&getComputedStyle(document.getElementById('nv-srch')).display==='none'&&getComputedStyle(document.getElementById('nv-eye')).display!=='none';document.getElementById('nv-eye').click();
        document.querySelector('#nvbar [data-nv=all]').click();document.querySelector('[data-nvpm]').click();document.querySelector('#nv-allb [data-nva="#b-sig"]').click();const pinned=(__qa.pref().nvPins||[]).includes('#b-sig')&&!!document.querySelector('.nvpin[data-k="#b-sig"]');
        document.querySelector('#nv-all [data-nvx]').click();
        document.body.classList.add('nvmv');nvSel(document.querySelector('.nvpin').id);document.getElementById('nvmv-zi').click();const z=document.querySelector('.nvpin').style.zoom;document.getElementById('nvmv-r').click();document.body.classList.remove('nvmv');
        return[dk==='#1d2127',lt==='#f5f6f9',bare,pinned,z==='1.15']})()""")
      print(('OK custom '+nm) if all(cu) else 'NG custom %s %s'%(nm,cu))
      dv=await E("""(()=>{document.getElementById('b-dev').click();document.querySelector('[data-dvt=pos]').click();const i=document.querySelector('[data-dvn="nv-loc"][data-k="z"]');if(!i)return[false];i.value='150';i.dispatchEvent(new Event('change',{bubbles:true}));const z=document.getElementById('nv-loc').style.zoom;
        document.querySelector('[data-dvnr="nv-loc"]').click();const z2=document.getElementById('nv-loc').style.zoom;document.getElementById('sh-dev').hidden=true;return[true,z==='1.5',z2==='']})()""")
      print(('OK dev '+nm) if all(dv) else 'NG dev %s %s'%(nm,dv))
      m=await E("""(()=>{document.getElementById('nvmode').click();const o=!document.getElementById('nv-mode').hidden;document.querySelector('[data-nvm=walk]').click();return[o,document.body.classList.contains('m-walk')]})()""")
      await pg.wait_for_timeout(200)
      t=await E("document.getElementById('nvmode').textContent")
      print(('OK mode '+nm) if all(m) and '徒歩' in t else 'NG mode %s %s %s'%(nm,m,t))
      c=await E("""(()=>{document.querySelector('#nvbar [data-nv=all]').click();document.querySelector('[data-nvc=classic]').click();return[!document.body.classList.contains('nv'),__qa.pref().nv===false]})()""")
      print(('OK classic '+nm) if all(c) else 'NG classic %s %s'%(nm,c))
      sw=await E("(()=>{document.getElementById('b-nvsw').click();const a=document.body.classList.contains('nv');const inMenu=[...document.querySelectorAll('.bsc [data-mk]')].some(b=>b.dataset.mk==='#b-nvsw');return[a,inMenu]})()")
      print(('OK switch '+nm) if all(sw) else 'NG switch %s %s'%(nm,sw))
      s1=await E("(()=>{document.querySelector('#nvbar [data-nv=classic]').click();const a=!document.body.classList.contains('nv');const vis=getComputedStyle(document.getElementById('b-nvgo')).display!=='none';document.getElementById('b-nvgo').click();return[a,vis,document.body.classList.contains('nv')]})()")
      print(('OK onetap '+nm) if all(s1) else 'NG onetap %s %s'%(nm,s1))
      print('ERR',errs[:2])
    await b.close()
asyncio.run(main())
