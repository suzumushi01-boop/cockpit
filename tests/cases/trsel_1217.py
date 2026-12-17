import os,asyncio,json
# 2026-12-17 総司令「鉄道に経路ボタン：通勤行き①②③・通勤帰り①②③・その他を選びやすく。名前の変更・増やす・消す。地図大・小や表示もパターンごとに記憶」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
P0={'train':True,'acDR':46,'trPat':[
 {'id':1,'name':'通勤行き①','from':'東船橋','via':[{'n':'津田沼','k':'tr'}],'to':'品川','lines':[],'use':[],'dur':{}},
 {'id':2,'name':'通勤帰り①','from':'品川','via':[{'n':'津田沼','k':'tr'}],'to':'東船橋','lines':[],'use':[],'dur':{},'view':{'t':1,'p':{'acDR':77}}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await ctx.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x',1);localStorage.setItem('cockpitnav',JSON.stringify(%s))}"%json.dumps(P0,ensure_ascii=False))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=lambda q:pg.evaluate(q)
    await J("document.getElementById('b-trsel').click()")
    L=await J("[...document.querySelectorAll('#trsel-list [data-tsel]')].map(e=>e.dataset.tsel+':'+e.firstChild.textContent).join('|')")
    print('OK selList' if L.startswith('1:通勤行き①|2:通勤帰り①|paste:') and not await J("document.getElementById('sh-trsel').hidden") else 'NG selList %s'%L)
    await J("document.querySelector('[data-tsel=\"1\"]').click()");await pg.wait_for_timeout(300)
    r=await J("[JSON.parse(localStorage.getItem('cockpitnav')).trRoute.to,document.getElementById('b-trsel').textContent,document.getElementById('sh-trsel').hidden].join(';')")
    print('OK pickNoView' if r=='品川;🚃 通勤行き①;true' else 'NG pickNoView %s'%r)
    await J("document.getElementById('b-trsel').click()");await J("document.querySelector('[data-tsel=\"2\"]').click()");await pg.wait_for_timeout(2200)
    r=await J("(o=>[o.trRoute.to,o.acDR,o.train].join(';'))(JSON.parse(localStorage.getItem('cockpitnav')))")
    print('OK pickView' if r=='東船橋;77;true' else 'NG pickView %s'%r)
    # 名前の変更・覚える・増やす・消す（2回押し）
    await J("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await J("document.getElementById('b-trp').click()")
    await J("(i=>{i.value='通勤行き②';i.dispatchEvent(new Event('change',{bubbles:true}))})(document.querySelector('[data-tpn=\"1\"]'))")
    await J("document.querySelector('[data-tpv=\"1\"]').click()")
    await J("document.getElementById('trp-add').click()")
    n=await J("JSON.parse(localStorage.getItem('cockpitnav')).trPat.map(p=>p.name+(p.view?'+v':'')).join(',')")
    await J("document.querySelector('[data-tpx=\"2\"]').click()");n1=await J("JSON.parse(localStorage.getItem('cockpitnav')).trPat.length")
    await J("document.querySelector('[data-tpx=\"2\"]').click()");n2=await J("JSON.parse(localStorage.getItem('cockpitnav')).trPat.length")
    print('OK editPats' if n=='通勤行き②+v,通勤帰り①+v,新しいパターン3+v' and n1==3 and n2==2 else 'NG editPats %s %s %s'%(n,n1,n2))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
