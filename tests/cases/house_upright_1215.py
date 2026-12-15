import os,asyncio
# 2026-12-15 総司令「住宅の地図で道路名が逆さまになる」：住宅もベクトル地図（文字は常に正立）。「戻る」が縮尺ボタンに重ならない
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    r=await pg.evaluate("""(()=>{const b=__qa.BASEDEF.find(x=>x.n==='住宅');const st=__qa.vHouse({layers:[{id:'building',type:'fill',paint:{}},{id:'building-3d',type:'fill-extrusion'},{id:'housenumber',type:'symbol','source-layer':'housenumber',layout:{}}]});
      return [!!b.vs,b.tw,st.layers[0].paint['fill-outline-color'],st.layers[1].layout.visibility,st.layers[2].layout['text-size']].join(',')})()""")
    print('OK houseVec' if r=='true,house,#8c7a62,none,12' else 'NG houseVec %s'%r)
    o=await pg.evaluate("""(()=>{const v=document.getElementById('vback');v.hidden=false;const a=v.getBoundingClientRect(),c=document.querySelector('#nd .zbx').getBoundingClientRect(),k=document.getElementById('back').getBoundingClientRect();
      const ov=(p,q)=>!(p.right<=q.left||q.right<=p.left||p.bottom<=q.top||q.bottom<=p.top);return [ov(a,c),ov(a,k),a.width>0].join(',')})()""")
    print('OK vbackFree' if o=='false,false,true' else 'NG vbackFree %s'%o)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
