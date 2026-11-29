import os
import json,asyncio
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
CALLS=[]
def route_obj(a,b,dist,dur,steps):
  return {"distance":dist,"duration":dur,"geometry":{"coordinates":[[a[1],a[0]],[(a[1]+b[1])/2+0.01*len(steps),(a[0]+b[0])/2],[b[1],b[0]]]},"legs":[{"steps":steps,"distance":dist,"duration":dur}]}
def st(d,t,name='',ref='',cls=None):
  return {"distance":d,"duration":t,"name":name,"ref":ref,"intersections":[{"classes":cls}] if cls else [{}],"maneuver":{"type":"turn","modifier":"left","location":[140.0,35.7]},"geometry":{"coordinates":[]}}
def osrm(u):
  CALLS.append(u.split('?')[1][:60] if '?' in u else u)
  co=u.split('/driving/')[1].split('?')[0].split(';');a=list(map(float,co[0].split(',')))[::-1];b=list(map(float,co[-1].split(',')))[::-1]
  q=parse_qs(urlparse(u).query)
  if 'exclude' in q and len(co)==2:
    R=[route_obj(a,b,42000,3600,[st(30000,2400,'国道14号','14'),st(12000,1200,'')]),route_obj(a,b,40000,3900,[st(10000,900,'国道357号','357'),st(30000,3000,'')])]
  elif len(co)==3:
    R=[route_obj(a,b,46000,4300,[st(46000,4300,'','')])]
  else:
    R=[route_obj(a,b,50000,2700,[st(5000,400,'国道14号','14'),st(40000,1900,'首都高速湾岸線','B',['motorway','toll']),st(5000,400,'')]),route_obj(a,b,47000,2900,[st(20000,1000,'東関東自動車道','E51',['motorway','toll']),st(27000,1900,'県道','')])]
  return {"code":"Ok","routes":R}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1000,'height':1400},has_touch=True,geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:print('CON',m.text[:300]) if 'RPERR' in m.text else None)
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'router.project-osrm.org' in u:return await r.fulfill(body=json.dumps(osrm(u)),content_type='application/json')
      if 'AddressSearch' in u:return await r.fulfill(body=json.dumps([{"geometry":{"coordinates":[140.33,35.60]},"properties":{"title":"成田"}}]),content_type='application/json')
      if 'nominatim' in u:return await r.fulfill(body='[]',content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/');await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2500)
    # mini drag
    bx=await pg.evaluate("(()=>{const r=document.getElementById('mwrap').getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]})()")
    c0=await pg.evaluate("document.getElementById('mwrap').className")
    cdp=await ctx.new_cdp_session(pg)
    async def touch(t,x,y):await cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]})
    await touch('touchStart',bx[0],bx[1])
    for i in range(1,8):await touch('touchMove',bx[0]+i*15,bx[1]+i*10);await pg.wait_for_timeout(20)
    await touch('touchEnd',0,0);await pg.wait_for_timeout(300)
    print('mini class',await pg.evaluate("document.getElementById('mwrap').className"))
    await pg.wait_for_timeout(1500)
    print('mini still browse after gps tick',await pg.evaluate("document.getElementById('mwrap').classList.contains('browse')"))
    await pg.evaluate("document.getElementById('mback').click()");await pg.wait_for_timeout(200)
    print('after back',await pg.evaluate("document.getElementById('mwrap').classList.contains('browse')"))
    # route compare
    await pg.evaluate("document.getElementById('b-rp').click()")
    await pg.fill('#rp-b','成田');await pg.evaluate("document.getElementById('rp-bf').requestSubmit()");await pg.wait_for_timeout(800)
    await pg.evaluate("document.querySelector('[data-rpp^=\"b:\"]').click()")
    await pg.evaluate("document.getElementById('rp-go').click()");await pg.wait_for_timeout(4000)
    print('ST',await pg.evaluate("document.getElementById('rp-st').textContent"))
    print(await pg.evaluate("[...document.querySelectorAll('#rp-list .rpc')].map(e=>e.innerText.replace(/\\n/g,' | ')).join('\\n')"))
    await pg.evaluate("document.querySelector('[data-rpk=hw]').click()");await pg.wait_for_timeout(300)
    print('chip',await pg.evaluate("document.getElementById('rpchip').textContent"))
    await pg.screenshot(path=os.environ.get('QA_OUT','/tmp')+'/r1.png')
    print('CALLS0',CALLS,errs)
    await pg.evaluate("document.getElementById('rpchip').click()");await pg.wait_for_timeout(200)
    await pg.evaluate("document.querySelector('[data-rpgo=gen]').click()");await pg.wait_for_timeout(500)
    print('guide?',await pg.evaluate("document.getElementById('sh-rp').hidden"))
    print('CALLS',CALLS);print('ERR',errs[:3]);await b.close()
asyncio.run(main())
