import os
import json,asyncio,re
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TT=[];exec(open(os.path.join(os.environ['QA_DIR'],'cases','t17.py')).read().split('async def main')[0].split("H=open")[0])
exec("\n".join(l for l in open(os.path.join(os.environ['QA_DIR'],'cases','t17.py')).read().split('async def main')[0].splitlines() if l.startswith(('def ','  ','CALLS'))))
def ttroute(a,b,dur,length,closed=False,extra=0):
  pts=[{'latitude':a[0]+(b[0]-a[0])*i/10+(extra if 3<=i<=8 else 0),'longitude':a[1]+(b[1]-a[1])*i/10} for i in range(11)]
  sec=[{'startPointIndex':2,'endPointIndex':5,'sectionType':'MOTORWAY'},{'startPointIndex':2,'endPointIndex':5,'sectionType':'TOLL_ROAD'},{'startPointIndex':6,'endPointIndex':7,'sectionType':'TRAFFIC','simpleCategory':'ROAD_CLOSURE' if closed else 'JAM','delayInSeconds':300}]
  return {'summary':{'lengthInMeters':length,'travelTimeInSeconds':dur,'trafficDelayInSeconds':300,'noTrafficTravelTimeInSeconds':dur-600,'historicTrafficTravelTimeInSeconds':dur-200},'legs':[{'points':pts}],'sections':sec,
   'guidance':{'instructions':[{'pointIndex':2,'maneuver':'ENTER_MOTORWAY','street':'京葉道路','message':'京葉道路に入る'},{'pointIndex':5,'maneuver':'TAKE_EXIT','street':'','roadNumbers':['E14'],'message':'出口'},{'pointIndex':8,'maneuver':'TURN_LEFT','street':'国道51号'}]}}
MODE={'mon':0};BODY=['{}']
def tt(u,method):
  q=parse_qs(urlparse(u).query);TT.append((method,q.get('routeType',[''])[0],q.get('alternativeType',[''])[0]))
  co=u.split('calculateRoute/')[1].split('/json')[0].split(':');a=list(map(float,co[0].split(',')));b=list(map(float,co[1].split(',')))
  if 'alternativeType' in q:
    MODE['mon']+=1;return {'routes':[ttroute(a,b,3600,50000),ttroute(a,b,2700,52000,extra=0.01)]}
  if method=='POST':
    sp=json.loads(BODY[0]).get('supportingPoints',[])
    return {'routes':[{'legs':[{'points':sp}],'summary':{'lengthInMeters':50000,'travelTimeInSeconds':3300,'trafficDelayInSeconds':600,'noTrafficTravelTimeInSeconds':2700,'historicTrafficTravelTimeInSeconds':3000}}]}
  if q.get('routeType')==['shortest']:return {'routes':[ttroute(a,b,4200,38000)]}
  if 'avoid' in q:return {'routes':[ttroute(a,b,3900,41000,extra=-0.01)]}
  return {'routes':[ttroute(a,b,3000,49000),ttroute(a,b,3100,51000,extra=0.02)]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1000,'height':1400},geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=''+os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'router.project-osrm.org' in u:return await r.fulfill(body=json.dumps(osrm(u)),content_type='application/json')
      if 'api.tomtom.com/routing' in u:
        BODY[0]=r.request.post_data or '{}';return await r.fulfill(body=json.dumps(tt(u,r.request.method)),content_type='application/json')
      if 'AddressSearch' in u:return await r.fulfill(body=json.dumps([{"geometry":{"coordinates":[140.33,35.60]},"properties":{"title":"成田"}}]),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({ttKey:'K'}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2000)
    await pg.evaluate("document.getElementById('b-rp').click()")
    await pg.fill('#rp-b','成田');await pg.evaluate("document.getElementById('rp-bf').requestSubmit()");await pg.wait_for_timeout(600)
    await pg.evaluate("document.querySelector('[data-rpp^=\"b:\"]').click()")
    await pg.evaluate("document.getElementById('rp-go').click()");await pg.wait_for_timeout(6000)
    print('ST',await pg.evaluate("document.getElementById('rp-st').textContent"))
    print(await pg.evaluate("[...document.querySelectorAll('#rp-list .rpc')].map(e=>e.innerText.replace(/\\n/g,' | ')).join('\\n')"))
    print('cnt',await pg.evaluate("document.getElementById('tt-cnt').textContent"))
    await pg.evaluate("document.querySelector('[data-rpgo=hw]').click()");await pg.wait_for_timeout(500)
    print('gd',(await pg.evaluate("document.getElementById('gd').innerText"))[:120])
    await pg.evaluate("window.__qa.ttMon().fail=2")   # 第039号：通信できたら失敗回数が0に戻ること
    for i in range(14):
      await pg.wait_for_timeout(10000)
      if await pg.evaluate("!document.getElementById('ttask').hidden"):break
    print('failAfter',await pg.evaluate("window.__qa.ttMon().fail"))
    print('ask',await pg.evaluate("document.getElementById('ttask').innerText"),'mon calls',MODE)
    await pg.evaluate("document.getElementById('tta-y').click()");await pg.wait_for_timeout(500)
    print('after',await pg.evaluate("document.getElementById('ttask').hidden"),(await pg.evaluate("document.getElementById('gd').innerText"))[:120])
    print('TT',TT[:12]);print('ERR',errs[:3]);await b.close()
asyncio.run(main())
