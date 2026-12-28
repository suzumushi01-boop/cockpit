import os,asyncio
# 2026-12-28 総司令「洗車したかどうかを簡単に記録したい。部位・洗浄・コーティングをチェック✅」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
PUTS=[]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u and r.request.method=='PUT':
        PUTS.append(u)
        if 'bad' in u:return await r.fulfill(status=500,body='x')
        return await r.fulfill(status=201,body='{}',content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    r=await E("""(async()=>{const s=__qa.stQ;s.spd=0;document.getElementById('b-rmenu').click();document.querySelector('#rmenu [data-rm=wash]').click();const open=!document.getElementById('sh-wash').hidden;
     const C=(k,n)=>document.querySelector(`#w-chk [data-wc="${k}"][data-wn="${n}"]`).click();
     C('area','ボディ');C('area','下回り');C('wash','アルカリ');C('wash','中性');C('coat','BRILA');C('coat','そのほか');const oi=document.getElementById('w-coat-o');const ov=!oi.hidden;oi.value='自作ワックス';oi.dispatchEvent(new Event('input'));
     const n0=__qa.washQ().length;document.getElementById('w-ok').click();const W=__qa.washQ(),e=W[W.length-1],n1=W.length-n0;
     const list=document.getElementById('w-list').textContent;
     __qa.wChkUi();const kept=[...document.querySelectorAll('#w-chk button.on')].map(b=>b.dataset.wn);
     document.getElementById('w-ok').click();const n2=__qa.washQ().length;
     return{open,ov,n:n1,chk:e.chk,txt:e.text,list:list.includes('✅'),kept,n2:n2-n0}})()""")
    await pg.screenshot(path='/tmp/w/washchk.png')
    c=r['chk']
    ok=r['open'] and r['ov'] and r['n']==1 and c['area']==['ボディ','下回り'] and c['wash']==['アルカリ','中性'] and c['coat']==['BRILA','そのほか'] and c['other']=='自作ワックス' and 'コーティング（BRILA・自作ワックス）' in r['txt'] and r['list'] and r['kept']==[] and r['n2']==1
    print('OK washChk' if ok else 'NG washChk %s'%r)
    # 12/28 総司令「写真もアップしたい。30枚くらい」「ワンドライブに保存して」
    q=await E("""(async()=>{window.__wTok=async()=>'TEST';const mk=(n,t)=>new File([new Uint8Array([1,2,3])],n,{type:t});
     __qa.odAcctSet(null);__qa.wPhSet([mk('a.jpg','image/jpeg')]);document.getElementById('w-ok').click();await new Promise(r=>setTimeout(r,300));const noSign=document.getElementById('w-ph-n').textContent;
     __qa.odAcctSet({username:'t'});const F=[];for(let i=0;i<30;i++)F.push(mk('IMG_'+i+'.HEIC','image/heic'));F.push(mk('bad.jpg','image/jpeg'));__qa.wPhSet(F);
     document.getElementById('w-ok').click();for(let k=0;k<50&&!/送れませんでした|保存しました/.test(document.getElementById('w-ph-n').textContent);k++)await new Promise(r=>setTimeout(r,100));
     const W=__qa.washQ(),e=W[W.length-1];return{noSign,txt:document.getElementById('w-ph-n').textContent,n:(e.photos||[]).length,phN:e.phN,dir:e.phDir,re:!!document.getElementById('w-ph-re')}})()""")
    ok=('サインイン' in q['noSign'] and q['n']==30 and q['phN']==31 and q['dir'].startswith('/Apps/CockpitNav/wash/') and q['re'] and '1枚は送れませんでした' in q['txt'] and len([u for u in PUTS if '/wash/' in u])>=31)
    print('OK washPhoto' if ok else 'NG washPhoto %s %d'%(q,len(PUTS)))
    # 12/28 22:51 総司令「部位を選んだ後、保存するボタンがない」：開いてすぐ画面の中に保存ボタンがあり、部位だけで保存できる
    v=await E("""(async()=>{document.getElementById('sh-wash').hidden=true;document.getElementById('b-wash').click();await new Promise(r=>setTimeout(r,200));const sh=document.querySelector('#sh-wash .shin');sh.scrollTop=0;
     const b=document.getElementById('w-ok').getBoundingClientRect(),S=sh.getBoundingClientRect();const vis=b.top>=S.top-1&&b.bottom<=S.bottom+9;
     for(let k=0;k<20;k++){const x=document.querySelector('#w-chk button.on');if(!x)break;x.click()}document.querySelector('#w-chk [data-wn="一部"]').click();const n0=__qa.washQ().length;document.getElementById('w-ok').click();
     const W=__qa.washQ();return{vis,n:W.length-n0,chk:W[W.length-1].chk}})()""")
    rs=await E("document.querySelectorAll('#w-chk button.on').length")
    print('OK saveVisible' if rs==0 and v['vis'] and v['n']==1 and v['chk']['area']==['一部'] else 'NG saveVisible %s'%v)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
