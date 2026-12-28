import os,asyncio
# 2026-12-29 総司令「10台を登録可に（今の7台はそのまま、新しく10台の枠）」「パソコン版」「インストールタイプとWebアクセス版」「違う端末に取り込ませる。受け入れるか確認してから」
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
    a=await E("""(async()=>{document.getElementById('b-dev3').click();await new Promise(r=>setTimeout(r,100));const n=document.querySelectorAll('#dev3-pick button').length;
     document.querySelector('[data-dpick="x3"]').click();const f=document.getElementById('dev-new');f.querySelector('[data-dnm]').value='会社のパソコン';f.querySelector('[data-dkind="pc"]').click();f.querySelector('[data-dinst="web"]').click();f.querySelector('[data-dnew]').click();
     const P=__qa.pref();const lab=document.querySelector('[data-dpick="x3"]').textContent;
     __qa.dpSend('ip16','menu');const L=__qa.dpGet().L;return{n,slot:P.devSlot,name:P.devName,kind:P.devKind,inst:P.devInst,lab,sent:L.length&&L[L.length-1].to==='ip16'&&L[L.length-1].cat==='menu',send:document.querySelectorAll('[data-dsend]').length>0}})()""")
    print('OK slots10' if a['n']==17 and a['slot']=='x3' and a['name']=='会社のパソコン' and a['kind']=='pc' and a['inst']=='web' and 'パソコン' in a['lab'] and a['send'] else 'NG slots10 %s'%a)
    c=await E("""(async()=>{const me=__qa.pref().devId;__qa.dpMerge({L:[{id:'pz1',to:me,from:'ip11k',fromName:'iPhone11Pro黒',cat:'menu',t:Date.now(),p:{menuQA:1}},{id:'pz2',to:'ipad',from:'ip11k',fromName:'x',cat:'all',t:Date.now(),p:{}}],done:{}});__qa.dpCheck();
     const box=document.getElementById('dp-ask'),t=box&&box.textContent,hasOk=!!(box&&box.querySelector('[data-dpok]'));box.querySelector('[data-dpno]').click();await new Promise(r=>setTimeout(r,500));
     const o=__qa.dpGet();return{t,hasOk,gone:!document.getElementById('dp-ask'),done:!!o.done.pz1,other:o.L.some(x=>x.id==='pz2'),applied:!!__qa.pref().menuQA}})()""")
    print('OK pushAsk' if c['t'] and 'iPhone11Pro黒' in c['t'] and c['hasOk'] and c['gone'] and c['done'] and c['other'] and not c['applied'] else 'NG pushAsk %s'%c)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
