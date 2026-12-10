import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 同じ場所に重なる便（空港の駐機場のような状態）と、低空で近い便
AC={"ac":[{"hex":"g%d"%i,"flight":"ANA%d"%(100+i),"t":"B788","lat":35.70+0.0003*i,"lon":140.01,"alt_baro":"ground","track":0,"gs":5} for i in range(6)]+
 [{"hex":"n1","flight":"JAL920","t":"A359","lat":35.701,"lon":140.0105,"alt_baro":2000,"track":90,"gs":120}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'],viewport={'width':430,'height':932})
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'routeset' in u:return await r.fulfill(body='[]',content_type='application/json')
      if 'workers.dev' in u or 'adsb.lol' in u:return await r.fulfill(body=json.dumps(AC),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({v:{big:{z:15}}}))")
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(1500)
    await pg.evaluate("document.getElementById('t-big').click();document.querySelector('[data-wx=ac]').click()");await pg.wait_for_timeout(5000)
    r=await pg.evaluate("""(()=>{const ms=[...document.querySelectorAll('#map .acm')];const vis=ms.filter(m=>!m.classList.contains('nol')&&!m.classList.contains('sm'));
      const bx=vis.map(m=>m.querySelector('span').getBoundingClientRect());let ov=0;for(let i=0;i<bx.length;i++)for(let j=i+1;j<bx.length;j++){const a=bx[i],b=bx[j];if(a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)ov++}
      return{n:ms.length,vis:vis.length,ov,near:vis.some(m=>m.querySelector('span').innerText.includes('JAL920')),cr:getComputedStyle(document.getElementById('map')).getPropertyValue('--cr')}})()""")
    print(r)
    print('OK declutter' if r['n']==7 and r['vis']<7 and r['ov']==0 else 'NG declutter')
    print('OK nearFirst' if r['near'] else 'NG nearFirst')
    # 電車モードでは現在地ボタンがパネルと重ならない
    await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(800)
    o=await pg.evaluate("(()=>{const b=document.getElementById('back').getBoundingClientRect();return ['trn','trbar'].every(id=>{const a=document.getElementById(id).getBoundingClientRect();return !(a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom)})})()")
    print('OK backClear' if o else 'NG backClear')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
