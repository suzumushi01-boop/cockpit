import os,asyncio
# 2027-01-01 総司令「圏外対応（提案の1・2・4）」：ルートのまわりの地図の枚数・圏外で淡色の画像地図に切り替えて札を出す・戻ったら元に・保存した範囲の外で知らせる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    n=await E("(()=>{const P=[];for(let i=0;i<=100;i++)P.push([35.70+i*0.0045,139.98]);const a=__qa.offTilesQ(P,{lat:36.15,lon:139.98});return[a.length,a.every(k=>/^1[2-6]\\/\\d+\\/\\d+$/.test(k)),new Set(a).size===a.length]})()")
    print('OK tiles' if 200<n[0]<2500 and n[1] and n[2] else 'NG tiles %s'%n)
    a=await E("__qa.offSetQ(true)");c=await E("__qa.offSetQ(false)")
    print('OK offMode' if a[0] and a[1] and a[2] in ('くっきり','すっきり') and not c[0] and not c[1] else 'NG offMode %s %s'%(a,c))
    o=await E("[__qa.offOutQ(2500),__qa.offOutQ(500)]")
    print('OK outSay' if o==[True,False] else 'NG outSay %s'%o)
    bt=await E("!!document.getElementById('b-offsave')&&!!document.querySelector('[data-rc=offAuto]')")
    print('OK ui' if bt else 'NG ui')
    mm=await E("__qa.offMultiQ()")
    print('OK multi' if mm[1]>mm[0]*1.5 else 'NG multi %s'%mm)
    ob=await E("__qa.offBtnQ()")
    print('OK offBtn' if ob[0][0]=='🗺 保存中…' and ob[0][1] and '保存しました' in ob[1] and not ob[2] else 'NG offBtn %s'%ob)
    fb=await E("__qa.rsFabQ()")
    print('OK rsFab' if fb==[1,True] else 'NG rsFab %s'%fb)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
