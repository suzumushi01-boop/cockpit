import os,asyncio,json
# 2026-12-24 総司令「その他に『地図』の見出しが無い。自動で戻して」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
P0={'menu2':{'tabs':[{'n':'道路','g':[{'n':'案内','i':['#b-dest','#b-meas']}]},{'n':'その他','g':[{'n':'設定','i':['#b-set']},{'n':'システム','i':['#b-hist']}]}],'hide':['#b-ins-adi']}}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await ctx.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('cockpitnav',JSON.stringify(%s))}"%json.dumps(P0,ensure_ascii=False))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    c=await E("JSON.parse(localStorage.getItem('cockpitnav')).menu2")
    oth=[t for t in c['tabs'] if t['n']=='その他'][0];g=oth['g'][0]
    print('OK added' if g['n']=='地図' and '#b-ins-adi' in g['i'] and '#b-rose' in g['i'] and '#b-meas' not in g['i'] and [x['n'] for x in oth['g'][1:]]==['設定','システム'] else 'NG added %s'%oth)   # 2点間は道路に置いたまま
    print('OK unhid' if '#b-ins-adi' not in c.get('hide',[]) else 'NG unhid')
    # 自分で消した後はもう足さない（一度だけ）
    await E("(()=>{const p=JSON.parse(localStorage.getItem('cockpitnav'));const t=p.menu2.tabs.find(t=>t.n==='その他');t.g=t.g.filter(g=>g.n!=='地図');localStorage.setItem('cockpitnav',JSON.stringify(p))})()")
    await pg.reload();await pg.wait_for_timeout(900)
    c2=await E("JSON.parse(localStorage.getItem('cockpitnav')).menu2")
    print('OK once' if not any(g['n']=='地図' for t in c2['tabs'] for g in t['g']) else 'NG once')
    hd=await E("(()=>{const b=[...document.querySelectorAll('.tabs [data-pg^=u]')].find(x=>x.textContent.trim()==='その他');return !!b})()")
    print('OK ui' if hd else 'NG ui')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
