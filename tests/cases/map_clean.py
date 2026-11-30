import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
FX=json.load(open(os.path.join(os.environ['QA_DIR'],'fixtures','liberty_layers.json'),encoding='utf-8'))
# 2026-12-01 総司令の希望：「すっきり」地図（明るい灰色の地・白い道路・水色の川・薄緑の公園・細い道の名前と小さな目印は出さない）
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    out=await pg.evaluate("s=>__qa.vClean(s)",FX);by={l['id']:l for l in out['layers']}
    pc=lambda i,k:(by[i].get('paint') or {}).get(k);vis=lambda i:(by[i].get('layout') or {}).get('visibility','visible')
    print('OK colors' if pc('background','background-color')=='#f3f2ef' and pc('water','fill-color')=='#9cd5ec' and pc('park','fill-color')=='#c8e9cb' and pc('road_minor','line-color')=='#ffffff' and pc('road_motorway','line-color')=='#fde293' and pc('road_minor_casing','line-color')=='#d2d2d2' else 'NG colors')
    print('OK lessClutter' if all(vis(i)=='none' for i in ('poi_r20','highway-name-minor','highway-name-path','landuse_residential','building-3d')) and vis('highway-name-major')=='visible' and vis('poi_r1')=='visible' else 'NG lessClutter')
    print('OK railNotWhite' if pc('road_major_rail','line-color')=='#a3a3a3' else 'NG railNotWhite')
    # 「ネイビー」：紺の地・建物の形・白い文字（2026-12-01 総司令の希望：建物があるタイプ）
    nv=await pg.evaluate("s=>__qa.vNavy(s)",FX);bn={l['id']:l for l in nv['layers']};pn=lambda i,k:(bn[i].get('paint') or {}).get(k);vn=lambda i:(bn[i].get('layout') or {}).get('visibility','visible')
    print('OK navy' if pn('background','background-color')=='#1e2839' and pn('building','fill-color')=='#27344b' and vn('building')=='visible' and pn('road_minor','line-color')=='#46546d' and pn('label_city','text-color')=='#e7eaf0' and pn('park','fill-color')=='#1f3d3b' else 'NG navy')
    n=0;nn=0
    for _ in range(12):
      t=(await pg.evaluate("document.getElementById('b-base').textContent")).replace('地図 ','')
      if t=='すっきり':n=1
      if t=='ネイビー':nn=1
      if n and nn:break
      await pg.evaluate("document.getElementById('b-base').click()");await pg.wait_for_timeout(200)
    print('OK inCycle' if n and nn else 'NG inCycle')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
