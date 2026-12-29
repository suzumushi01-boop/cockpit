import os,asyncio
# 2026-12-29 総司令「縦2画面で大地図の🛰️が ⏫＋−⏬ の下に隠れて押せない（375×812・402×874）。MENU と同じように重ならない所へ」「🛑 一時停止を『踏切 注意』の隣に」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    for W,Hh in((375,812),(402,874)):
      pg=await (await b.new_context(viewport={'width':W,'height':Hh})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
      async def route(r):
        u=r.request.url
        if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
        if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
        return await r.abort()
      await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
      await E("document.getElementById('go').click()");await pg.wait_for_timeout(4000)
      a=await E("""(()=>{const out={};for(const id of['b-sat','b-satm','b-rmenu']){const e=document.getElementById(id);if(!e||!e.offsetParent){out[id]='hidden';continue}const r=e.getBoundingClientRect(),cx=r.left+r.width/2,cy=r.top+r.height/2,t=document.elementFromPoint(cx,cy);out[id]=t&&(t===e||e.contains(t))?'ok':'covered:'+(t&&(t.id||t.className))}return out})()""")
      print(('OK sat%d'%W) if all(v in('ok','hidden') for v in a.values()) and a['b-sat']=='ok' else 'NG sat%d %s'%(W,a))
      if W==375:
        o=await E("(()=>{const c=JSON.parse(JSON.stringify(__qa.mnDef?__qa.mnDef():null));return document.getElementById('b-stp')?[...document.querySelectorAll('.pg[data-p] button')].map(b=>b.id).filter(Boolean):null})()")
        i=o.index('b-lc') if o and 'b-lc' in o else -1
        print('OK stpNext' if i>=0 and o[i+1]=='b-stp' else 'NG stpNext %s'%(o[max(0,i-2):i+4] if o else o))
      print('ERR',errs[:2])
    await b.close()
asyncio.run(main())
