import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-14 総司令「飛行場を選ぶと遅延などの情報を出発・到着で」「日本航空・全日空・その他×国内線・国際線をチェックで」
from datetime import datetime,timedelta,timezone
J=timezone(timedelta(hours=9));now=datetime.now(J)
T=lambda m:(now+timedelta(minutes=m)).strftime('%H:%M')
DEP=[{'odpt:airline':'odpt.Operator:JAL','odpt:flightNumber':['JL101'],'odpt:scheduledDepartureTime':T(30),'odpt:estimatedDepartureTime':T(55),'odpt:destinationAirport':'odpt.Airport:ITM','odpt:flightStatus':'odpt.FlightStatus:Delayed','odpt:departureGate':'15'},
     {'odpt:airline':'odpt.Operator:ANA','odpt:flightNumber':['NH211'],'odpt:scheduledDepartureTime':T(40),'odpt:destinationAirport':'odpt.Airport:LHR','odpt:flightStatus':'odpt.FlightStatus:Cancelled'},
     {'odpt:airline':'odpt.Operator:SKY','odpt:flightNumber':['BC501'],'odpt:scheduledDepartureTime':T(50),'odpt:destinationAirport':'odpt.Airport:FUK'}]
ARR=[{'odpt:airline':'odpt.Operator:JAL','odpt:flightNumber':['JL100'],'odpt:scheduledArrivalTime':T(10),'odpt:estimatedArrivalTime':T(20),'odpt:originAirport':'odpt.Airport:ITM'}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844},timezone_id='Asia/Tokyo')).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    Q=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.odpt.org' in u:
        Q.append(u)
        if 'FlightInformationArrival' in u:return await r.fulfill(body=json.dumps(ARR),content_type='application/json')
        if 'FlightInformationDeparture' in u:return await r.fulfill(body=json.dumps(DEP),content_type='application/json')
        if 'odpt:Airport' in u:return await r.fulfill(body=json.dumps([{'owl:sameAs':'odpt.Airport:ITM','odpt:airportTitle':{'ja':'伊丹'}},{'owl:sameAs':'odpt.Airport:LHR','odpt:airportTitle':{'ja':'ロンドン'}},{'owl:sameAs':'odpt.Airport:FUK','odpt:airportTitle':{'ja':'福岡'}}]),content_type='application/json')
        if 'FlightStatus' in u:return await r.fulfill(body=json.dumps([{'owl:sameAs':'odpt.FlightStatus:Delayed','odpt:flightStatusTitle':{'ja':'遅延'}},{'owl:sameAs':'odpt.FlightStatus:Cancelled','odpt:flightStatusTitle':{'ja':'欠航'}}]),content_type='application/json')
        return await r.fulfill(body='[]',content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({odKey:'TESTKEY'}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("__qa.acSetList([{id:'a1',cs:'JAL100',reg:'JA8980',alt:900,lat:35.5,lon:139.8},{id:'a2',cs:'JAL101 ',reg:'JA8980',alt:0,lat:35.55,lon:139.78}])")
    await pg.evaluate("document.getElementById('b-fb').click()");await pg.wait_for_timeout(1200)
    t=await pg.evaluate("document.getElementById('fb-list').innerText")
    q=[u for u in Q if 'FlightInformationDeparture' in u]
    print('OK fbList' if 'JL101' in t and '25分遅れ' in t and '伊丹' in t and '欠航' in t and 'BC501' in t and q and 'departureAirport=odpt.Airport:HND' in q[0] else 'NG fbList %r %s'%(t,q[:1]))
    print('OK fbBoth' if '🛬' in t and 'JL100' in t and '🛫' in t and 'JA8980' in t and '上空900m' in t and '前の便 JL100' in t else 'NG fbBoth %r'%t)
    await pg.evaluate("(()=>{const c=document.querySelector('[data-fbc=anaI]');c.click()})()");await pg.wait_for_timeout(200)
    t2=await pg.evaluate("document.getElementById('fb-list').innerText")
    c=await pg.evaluate("[__qa.fbCat('odpt.Operator:JAL','odpt.Airport:ITM'),__qa.fbCat('odpt.Operator:ANA','odpt.Airport:LHR'),__qa.fbCat('odpt.Operator:SKY','odpt.Airport:FUK')]")
    print('OK fbFilter' if 'NH211' not in t2 and 'JL101' in t2 and c==['jalD','anaI','othD'] else 'NG fbFilter %r %s'%(t2,c))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
