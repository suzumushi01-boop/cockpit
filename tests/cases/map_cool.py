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
    # 2026-12-02 道路：国道＝赤・県道＝緑・ほか＝黄色／鉄道：JR＝黒白の入れ違い、私鉄＝細い黒線に短い枝
    q=await pg.evaluate("""(()=>{const st={layers:[
      {id:'道路中心線色0',type:'line',source:'v','source-layer':'RdCL',paint:{'line-color':'#fff','line-width':['let','width',['get','vt_width'],['interpolate',['linear'],['zoom'],11,1,23,['var','width']]]}},
      {id:'鉄道中心線0',type:'line',source:'v','source-layer':'RailCL',minzoom:11,maxzoom:17,filter:['==',['get','vt_lvorder'],0],paint:{'line-color':'#666','line-width':['let','width',['match',['get','vt_rtcode'],'JR',600,'JR以外',600,0],['var','width']]}},
      {id:'鉄道中心線旗竿0',type:'line',source:'v','source-layer':'RailCL',paint:{'line-color':'#fff'}},
      {id:'註記',type:'symbol',source:'v','source-layer':'Anno',layout:{}}]};
      const o=vCool(st).layers,f=id=>o.find(l=>l.id===id),rc=f('道路中心線色0').paint['line-color'],T=JSON.stringify(rc),rl=JSON.stringify(f('鉄道中心線0').paint);
      const ids=o.map(l=>l.id),sym=ids.indexOf('註記');
      return{road:/"国道","#e23b2e"/.test(T)&&/"都道府県道","#2fae4a"/.test(T)&&/"#ffe36b"\\]/.test(T)&&T.includes('"高速自動車国道等"],"#17663a"')&&T.includes('"vt_motorway"],1],"#2f6fd6"'),hwW:JSON.stringify(f('道路中心線色0').paint['line-width']||null),rail:rl.includes('rgb(20,20,20)')&&rl.includes('"JR以外",280'),
        branch:!!f('鉄道中心線0私鉄枝')&&JSON.stringify(f('鉄道中心線0私鉄枝').filter).includes('JR以外')&&!!f('鉄道中心線0私鉄枝').paint['line-dasharray'],
        z17:['JR記号z17','JR記号z17白','私鉄記号z17','私鉄記号z17枝'].every(i=>ids.indexOf(i)>=0&&ids.indexOf(i)<sym),keep17:f('鉄道中心線0').maxzoom===17}})()""")
    print('OK roadColors' if q['road'] and '1.6' in q['hwW'] else 'NG roadColors %s'%q)
    print('OK railSymbols' if q['rail'] and q['branch'] and q['z17'] and q['keep17'] else 'NG railSymbols %s'%q)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
