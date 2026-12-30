import os,asyncio
# 2026-12-31 総司令「診断関係はまとめてメニューから」「診断や記録も音声で覚えておいて、運転しない時にまとめてチャットにコピーやGitHubに」「電池の節約モード・強化モードを切り替え」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pops=[];ctx.on('page',lambda q:pops.append(q.url))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    o=await E("[...document.querySelectorAll('.pg[data-p] button')].map(b=>b.id)")
    print('OK inMenu' if 'b-diag' in o and 'b-pwr' in o else 'NG inMenu')
    G="(la,lo,sp,h)=>__qa.gpsOk({timestamp:Date.now(),coords:{latitude:la,longitude:lo,accuracy:5,altitude:5,speed:sp/3.6,heading:h}})"
    await E(f"({G})(35.712345,139.912345,40,90)")
    v=await E("(()=>{__qa.pref().vc='常時';const n0=__qa.dlog().length;const r=__qa.vQuickQ(['メモ 交差点で向きがずれた'],false);const L=__qa.dlog(),e=L[L.length-1];return[r,L.length-n0,e.x,e.k,e.p,e.d.includes('向き：')]})()")
    print('OK voiceMemo' if v[0]==1 and v[1]==1 and '交差点' in v[2] and v[3]=='voice' and v[4]==[35.712,139.912] and v[5] else 'NG voiceMemo %s'%v)
    u=await E("(()=>{const n0=__qa.dlog().length;__qa.vQuickQ(['取り消し'],false);return n0-__qa.dlog().length})()")
    print('OK undo' if u==1 else 'NG undo %s'%u)
    await E("__qa.vQuickQ(['記録して'],false)")
    await E("document.getElementById('b-diag').click()");await pg.wait_for_timeout(300)
    d=await E("[!document.getElementById('sh-diag').hidden,document.getElementById('dg-now').textContent.includes('GPS：'),document.getElementById('dg-n').textContent]")
    print('OK sheet' if d[0] and d[1] and d[2]!='0' else 'NG sheet %s'%d)
    g=await E("(()=>{let u='';const o=window.open;window.open=x=>{u=x;return null};document.getElementById('dg-gh').click();window.open=o;return u})()")
    print('OK github' if g.startswith('https://github.com/suzumushi01-boop/cockpit/issues/new?title=') and len(g)<20000 and '139.912' in __import__('urllib.parse').parse.unquote(g) and '139.912345' not in __import__('urllib.parse').parse.unquote(g) else 'NG github %s'%g[:120])
    w=await E("(()=>{__qa.pref().pwr={car:'save'};const a=__qa.pwrNow();__qa.vQuickQ(['強化モード'],false);return[a,__qa.pwrNow(),__qa.pref().pwr.car]})()")
    print('OK power' if w==['save','full','full'] else 'NG power %s'%w)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
