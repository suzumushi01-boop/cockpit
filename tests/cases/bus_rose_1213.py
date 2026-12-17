import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-13 総司令「方向板はどの地図でも・表示非表示」「歩行時にはバス停／クルマの時も表示非表示」
OV={'elements':[{'type':'node','id':9,'lat':35.6942,'lon':139.9833,'tags':{'highway':'bus_stop','name':'テスト停留所'}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    BQ=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api.de' in u and 'bus_stop' in u:BQ.append(u);return await r.fulfill(body=json.dumps(OV),content_type='application/json')
      if 'overpass-api.de' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({walk:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    r=await pg.evaluate("""(()=>{const m=document.getElementById('mrose'),a=getComputedStyle(m).display,lb=document.getElementById('b-rosem');lb.click();const b=getComputedStyle(m).display,t=lb.textContent;lb.click();
      const B=document.getElementById('b-rose');B.click();B.click();const c=getComputedStyle(document.getElementById('rose')).display;B.click();return{a,b,t,c,n:m.querySelectorAll('text').length,d:getComputedStyle(document.getElementById('rose')).display}})()""")
    print('OK roseMini' if r['a']!='none' and r['n']>=12 else 'NG roseMini %s'%r)
    # 2026-12-18 大の方向板は ON → HDG UPのときだけ → OFF の3つ。2回押すと OFF
    print('OK roseToggle' if r['b']=='none' and 'OFF' in r['t'] and r['c']=='none' and r['d']!='none' else 'NG roseToggle %s'%r)
    await pg.evaluate("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:1.3,heading:0}});__qa.poiMap().setZoom(17,{animate:false})");await pg.wait_for_timeout(3500)
    n=await pg.evaluate("document.querySelectorAll('#map .cvm').length")
    b0=len(BQ)
    print('OK busWalk' if BQ and n>=1 else 'NG busWalk %s %s'%(len(BQ),n))
    t=await pg.evaluate("(()=>{const b=document.getElementById('b-busw');b.click();return b.textContent})()");await pg.wait_for_timeout(300)
    n2=await pg.evaluate("document.querySelectorAll('#map .cvm').length")
    print('OK busWalkOff' if n2==0 and 'OFF' in t else 'NG busWalkOff %s %s'%(n2,t))
    c=await pg.evaluate("document.getElementById('b-busc').textContent")
    print('OK busCarDefault' if 'OFF' in c else 'NG busCarDefault %s'%c)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
