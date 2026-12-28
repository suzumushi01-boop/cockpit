import os,asyncio
# 2026-12-29 総司令「開発モード：中身を整形して読めるように・設定の中身を見て直せる・ボタンの位置を数字で調整・プログラムを学べるガイド」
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
    await E("__qa.pref().ttKey='SECRET123';document.getElementById('b-dev').click()");await pg.wait_for_timeout(800)
    g=await E("({open:!document.getElementById('sh-dev').hidden,txt:document.getElementById('dv-body').textContent,j:document.querySelectorAll('#dv-body [data-dvj]').length})")
    print('OK guide' if g['open'] and 'HTML' in g['txt'] and 'JavaScript' in g['txt'] and g['j']>=5 else 'NG guide %s'%{**g,'txt':g['txt'][:80]})
    await E("document.querySelector('#dv-body [data-dvj]').click()");await pg.wait_for_timeout(500)
    await E("document.getElementById('dv-q').value='RMI';document.getElementById('dv-go').click()");await pg.wait_for_timeout(500)
    s=await E("({lines:(document.getElementById('dv-pre').textContent.match(/\\n/g)||[]).length,mark:document.querySelectorAll('#dv-pre mark').length,sec:document.getElementById('dv-sec').selectedOptions[0].textContent,n:document.querySelectorAll('#dv-sec option').length})")
    print('OK srcView' if s['lines']>20 and s['mark']>=1 and s['n']>30 and 'MENU' in s['sec'] else 'NG srcView %s'%s)
    c=await E("""(()=>{document.querySelector('[data-dvt=cfg]').click();const t=document.getElementById('dv-cfg').value;let o;try{o=JSON.parse(t)}catch(e){return{bad:1}}return{hasSecret:t.includes('SECRET123')||'ttKey' in o,n:Object.keys(o).length}})()""")
    print('OK cfgView' if not c.get('bad') and not c['hasSecret'] and c['n']>10 else 'NG cfgView %s'%c)
    q=await E("""(()=>{document.querySelector('[data-dvt=pos]').click();const i=document.querySelector('[data-dvp="favq"][data-k="x"]');i.value='50';i.dispatchEvent(new Event('change',{bubbles:true}));
     const m=__qa.pref().mvpos['favq'];const el=document.getElementById('favq'),par=el.offsetParent.getBoundingClientRect(),r=el.getBoundingClientRect();return{x:m.x,rel:(r.left-par.left)/par.width}})()""")
    print('OK posEdit' if abs(q['x']-0.5)<1e-6 and abs(q['rel']-0.5)<0.02 else 'NG posEdit %s'%q)
    f=await E("__qa.dvFmt('function a(){if(x){y();z()}else{w(\"a;b{c}\")}}','js')")
    print('OK fmt' if f.count('\n')>=4 and '"a;b{c}"' in f else 'NG fmt %r'%f)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
