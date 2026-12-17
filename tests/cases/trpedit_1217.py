import os,asyncio,json
# 2026-12-17 総司令「行きと帰りで違う経路のとき、新しく登録する空のパターンは？」：空から作る・この経路を直す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
P0={'train':True,'trPat':[{'id':1,'name':'通勤 行き','from':'東船橋','via':[{'n':'津田沼','k':'tr'}],'to':'品川','lines':[],'use':[],'dur':{}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(P0,ensure_ascii=False))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=pg.evaluate
    await J("document.getElementById('b-trp').click()")
    await J("document.getElementById('trp-new').click()")
    st=await J("[document.querySelector('[data-trf=from]')?.value??'',document.getElementById('trp-name').value].join('|')")
    # 駅を入れる（入力欄 → change）
    await J("""(()=>{const set=(sel,v)=>{const i=document.querySelector(sel);i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}))};set('[data-trf=from]','品川');set('#tr-goal','東船橋')})()""")
    await J("document.getElementById('trp-name').value='通勤 帰り②';document.getElementById('trp-save').click()")
    L=await J("JSON.parse(localStorage.getItem('cockpitnav')).trPat.map(p=>p.name+':'+p.from+'>'+p.to).join(',')")
    print('OK newEmpty' if st.startswith('|通勤 帰り') and L=='通勤 行き:東船橋>品川,通勤 帰り②:品川>東船橋' else 'NG newEmpty %s %s'%(st,L))
    # この経路を直す → 降りる駅を変えて上書き保存（新しく増えない）
    await J("document.querySelector('[data-tpe=\"1\"]').click()")
    e=await J("(document.querySelector('.trpe')||{}).textContent||''")
    await J("""(()=>{const i=document.querySelector('#tr-goal');i.value='新橋';i.dispatchEvent(new Event('change',{bubbles:true}))})()""")
    await J("document.getElementById('trp-save').click()")
    L=await J("JSON.parse(localStorage.getItem('cockpitnav')).trPat.map(p=>p.name+':'+p.from+'>'+p.to).join(',')")
    print('OK editOverwrite' if '通勤 行き」を直しています' in e and L=='通勤 行き:東船橋>新橋,通勤 帰り②:品川>東船橋' else 'NG editOverwrite %s %s'%(e,L))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
