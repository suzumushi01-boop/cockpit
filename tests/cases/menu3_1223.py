import os,asyncio
# 2026-12-23 総司令「第二階層も第一階層と同じように見出しだけ表示して3段目に項目を入れてみて」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    S="""(()=>{const vis=e=>!!e.getClientRects().length;const bg=document.getElementById('bgw'),pg=document.querySelector('.bsc .pg.on');
      return {row2:vis(bg),heads:[...document.querySelectorAll('#bgs button')].map(b=>b.textContent),on:(document.querySelector('#bgs .on')||{}).textContent,
       items:[...pg.children].filter(vis).map(e=>e.textContent.trim()).filter(Boolean),lgh:[...pg.querySelectorAll('.lgh')].filter(vis).length,tab:(document.querySelector('.tabs .on')||{}).textContent,
       rows:[document.querySelector('.bfix'),bg,document.querySelector('.bscw')].map(e=>Math.round(e.getBoundingClientRect().top))}})()"""
    await E("[...document.querySelectorAll('.tabs [data-pg^=u]')].find(b=>b.textContent==='道路').click()");await pg.wait_for_timeout(200)
    a=await E(S)
    ok=a['row2'] and a['tab']=='道路' and a['heads'][:1]==['案内'] and len(a['heads'])>=2 and a['on']=='案内' and '目的地・★' in a['items'] and a['lgh']==0 and a['rows'][0]<a['rows'][1]<a['rows'][2]
    print('OK three' if ok else 'NG three %s'%a)
    # 2つ目の見出しを押すと、3段目がその項目だけになる
    h2=a['heads'][1]
    await E("document.querySelectorAll('#bgs button')[1].click()");await pg.wait_for_timeout(200)
    c=await E(S)
    print('OK switch' if c['on']==h2 and '目的地・★' not in c['items'] and len(c['items'])>0 else 'NG switch %s'%c)
    # その他 › 設定 に「メニュー 3段」。タブを変えて戻ると、見出しを覚えている
    await E("[...document.querySelectorAll('.tabs [data-pg^=u]')].find(b=>b.textContent==='その他').click()");await pg.wait_for_timeout(150)
    await E("[...document.querySelectorAll('#bgs button')].find(b=>b.textContent==='設定').click()");await pg.wait_for_timeout(150)
    d=await E(S)
    print('OK setting' if 'メニュー 3段' in d['items'] and '🧩 メニューを編集' in d['items'] else 'NG setting %s'%d)
    await E("[...document.querySelectorAll('.tabs [data-pg^=u]')].find(b=>b.textContent==='道路').click()");await pg.wait_for_timeout(150)
    e=await E(S)
    await pg.reload();await pg.wait_for_timeout(900);await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    f=await E(S)
    print('OK remember' if e['on']==h2 and f['on']==h2 and f['tab']=='道路' else 'NG remember %s %s'%(e['on'],f['on']))
    # 項目のボタンは今までどおり動く（目的地の画面が開く）
    await E("document.querySelectorAll('#bgs button')[0].click()");await pg.wait_for_timeout(100)
    await E("[...document.querySelectorAll('.bsc .pg.on button')].find(b=>b.textContent.trim()==='目的地・★').click()");await pg.wait_for_timeout(300)
    op=await E("!document.getElementById('sh-dest').hidden")
    print('OK works' if op else 'NG works')
    await E("document.getElementById('sh-dest').hidden=true")
    # 2段に戻せる（見出しの段が消え、項目は全部・見出しの文字も並ぶ）
    await E("document.getElementById('b-menu3').click()");await pg.wait_for_timeout(200)
    g=await E(S)
    print('OK back2' if not g['row2'] and g['lgh']>=2 and '目的地・★' in g['items'] and len(g['items'])>len(f['items']) else 'NG back2 %s'%g)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
