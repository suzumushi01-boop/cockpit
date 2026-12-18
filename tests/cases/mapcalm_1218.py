# 2026-12-18 総司令「黄色は目障り。細い道は薄い水色か薄い緑に（今の色も残す）」「地図ボタンの候補を設定で選んだものだけに」「航空写真に道路を重ねた地図」
import os,asyncio,sys
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
JS=r"""(()=>{const q=window.__qa,out=[];const ok=(n,c)=>out.push((c?'OK ':'NG ')+n);
 const mk=()=>({sources:{v:{type:'vector'}},layers:[{id:'背景',type:'background'},{id:'建物',type:'fill','source-layer':'BldA'},{id:'等高線',type:'line','source-layer':'Cntr'},
  {id:'道路中心線色1',type:'line','source-layer':'RdCL',paint:{'line-color':'rgba(255,230,190,1)','line-width':2}},{id:'地名',type:'symbol','source-layer':'Anno',paint:{}}]});
 const a=JSON.stringify(q.vCalm(mk()));ok('calmAqua',a.includes('#a6dcf2')&&!a.includes('#ffe36b')&&a.includes('#e23b2e'));
 localStorage;const p=JSON.parse(localStorage.getItem('cockpitnav')||'{}');
 const ph=q.vPhoto(mk());ok('photoAqua',JSON.stringify(ph.layers).includes('#a6dcf2')&&!JSON.stringify(ph.layers).includes('#ffe36b'));ok('photoFirst',ph.layers[0].type==='raster'&&ph.sources.photo.tiles[0].includes('seamlessphoto'));
 ok('photoKeep',!ph.layers.some(l=>l.type==='fill'||l.type==='background'||l['source-layer']==='Cntr')&&ph.layers.some(l=>l['source-layer']==='RdCL')&&ph.layers.some(l=>l.type==='symbol'));
 ok('stdKept',q.baseCands().some(b=>b.n==='標準')&&q.baseCands().some(b=>b.n==='おだやか')&&q.baseCands().some(b=>b.n==='航空写真＋道路'));
 const bs=[...document.querySelectorAll('#bsel [data-bsel]')];ok('bselList',bs.length===q.baseCands().length);
 for(const b of bs){if(!['標準','おだやか','航空写真＋道路'].includes(b.dataset.bsel)){b.checked=false;b.dispatchEvent(new Event('change',{bubbles:true}))}}
 ok('cand3',q.baseCands().map(b=>b.n).join()==='標準,おだやか,航空写真＋道路');
 ok('cycle',q.baseNext('標準')==='おだやか'&&q.baseNext('おだやか')==='航空写真＋道路'&&q.baseNext('航空写真＋道路')==='標準'&&q.baseNext('夜')==='標準');
 for(const b of bs)if(b.checked&&b.dataset.bsel!=='標準'){b.checked=false;b.dispatchEvent(new Event('change',{bubbles:true}))}
 const last=bs.find(b=>b.dataset.bsel==='標準');last.checked=false;last.dispatchEvent(new Event('change',{bubbles:true}));ok('keepOne',last.checked&&q.baseCands().length===1);
 document.getElementById('bsel-all').click();ok('all',q.baseCands().length===bs.length);
 const sel=document.getElementById('calm-rd');sel.value='mint';sel.dispatchEvent(new Event('change'));ok('calmMint',JSON.stringify(q.vCalm(mk())).includes('#bfe8b8'));
 return out})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':770})).new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    r=await pg.evaluate(JS)
    for x in r:print(x)
    print('ERR',errs[:3])
    await b.close()
asyncio.run(main())
