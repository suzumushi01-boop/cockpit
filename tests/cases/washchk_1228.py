import os,asyncio
# 2026-12-28 総司令「洗車したかどうかを簡単に記録したい。部位・洗浄・コーティングをチェック✅」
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
    r=await E("""(async()=>{const s=__qa.stQ;s.spd=0;document.getElementById('b-rmenu').click();document.querySelector('#rmenu [data-rm=wash]').click();const open=!document.getElementById('sh-wash').hidden;
     const C=(k,n)=>document.querySelector(`#w-chk [data-wc="${k}"][data-wn="${n}"]`).click();
     C('area','下回り');C('wash','アルカリ');C('wash','中性');C('coat','BRILA');C('coat','そのほか');const oi=document.getElementById('w-coat-o');const ov=!oi.hidden;oi.value='自作ワックス';oi.dispatchEvent(new Event('input'));
     const n0=__qa.washQ().length;document.getElementById('w-ok').click();const W=__qa.washQ(),e=W[W.length-1],n1=W.length-n0;
     const list=document.getElementById('w-list').textContent;
     __qa.wChkUi();const kept=[...document.querySelectorAll('#w-chk button.on')].map(b=>b.dataset.wn);
     document.getElementById('w-ok').click();const n2=__qa.washQ().length;
     return{open,ov,n:n1,chk:e.chk,txt:e.text,list:list.includes('✅'),kept,n2:n2-n0}})()""")
    await pg.screenshot(path='/tmp/w/washchk.png')
    c=r['chk']
    ok=r['open'] and r['ov'] and r['n']==1 and c['area']==['ボディ','下回り'] and c['wash']==['アルカリ','中性'] and c['coat']==['BRILA','そのほか'] and c['other']=='自作ワックス' and 'コーティング（BRILA・自作ワックス）' in r['txt'] and r['list'] and set(r['kept'])>={'ボディ','下回り','アルカリ','BRILA'} and r['n2']==2
    print('OK washChk' if ok else 'NG washChk %s'%r)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
