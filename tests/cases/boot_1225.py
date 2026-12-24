import os,asyncio,json,time
# 2026-12-25 総司令「バージョンが出なくなった・開けても固まってる」：60日をすぎた記録に欠けた点（null）があると、起動の途中で止まっていた
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
NOW=int(time.time()*1000);DAY=86400000
T=[{'id':1,'start':NOW-70*DAY-600000,'end':NOW-70*DAY,'dist':3000,'pts':[[35.7,139.9],None,[35.71,139.91],[None,None],[35.72,139.92]]},{'id':2,'start':NOW-61*DAY,'end':NOW-61*DAY+1,'pts':[{'lat':35.7,'lon':139.9},{'lat':35.71,'lon':139.91}]}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await ctx.add_init_script("localStorage.setItem('cockpitnav','{}');localStorage.setItem('cockpitnav-trips',%s)"%json.dumps(json.dumps(T)))
    await pg.goto('https://app/');await pg.wait_for_timeout(1500)
    v=await pg.evaluate("(document.getElementById('startv')||{}).textContent")
    print('OK booted' if v.startswith('Ver.') else 'NG booted %s'%v)
    o=await pg.evaluate("JSON.parse(localStorage.getItem('trkOld')||'[]')")
    print('OK keptGood' if len(o)==1 and len(o[0]['p'])>=2 else 'NG keptGood %s'%o)
    # 起動の途中で止まったら、スタート画面に理由を出す
    await pg.evaluate("window.__booted=0;window.dispatchEvent(new ErrorEvent('error',{message:'test boom',lineno:12}))")
    t=await pg.evaluate("document.getElementById('startv').textContent")
    print('OK showErr' if '起動エラー' in t and 'test boom' in t else 'NG showErr %s'%t)
    print('ERR',errs[:2])
    await b.close()
asyncio.run(main())
