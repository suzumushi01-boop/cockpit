import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-02 総司令の希望：標準の地図はオレンジではなく、薄い青・緑の基調にする
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    r=await pg.evaluate("""(()=>{const st={layers:[
      {id:'建築物0','source-layer':'BldA',type:'fill',paint:{'fill-color':['match',['get','vt_code'],3101,'rgba(255,230,190,1)',3102,'rgba(255,187,153,1)',3103,'rgba(255,119,51,1)','rgba(0,0,0,0)']}},
      {id:'建築物の外周線0','source-layer':'BldA',type:'line',paint:{'line-color':'rgba(255,135,75,1)'}},
      {id:'水域','source-layer':'WA',type:'fill',paint:{'fill-color':'rgba(190,210,255,1)'}}]};
      const o=vCool(st),t=JSON.stringify(o.layers);
      const rgb=[...t.matchAll(/rgba\\((\\d+),(\\d+),(\\d+)/g)].map(m=>[+m[1],+m[2],+m[3]]).filter(c=>c.join()!=='0,0,0');
      return{orange:/255,(230,190|187,153|119,51|135,75)/.test(t),cool:rgb.every(c=>c[2]>=c[0]),pale:rgb.filter(c=>c.join()!=='150,184,212').every(c=>Math.min(...c)>=180),water:t.includes('190,210,255')}})()""")
    print('OK noOrange' if not r['orange'] else 'NG noOrange %s'%r)
    print('OK blueGreen' if r['cool'] and r['pale'] else 'NG blueGreen %s'%r)
    print('OK waterKept' if r['water'] else 'NG waterKept %s'%r)
    import re;print('OK standardUses' if re.search(r"\{n:'標準',vs:'gsi',tw:'cool'",H) else 'NG standardUses')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
