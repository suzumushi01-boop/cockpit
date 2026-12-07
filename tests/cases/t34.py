import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 模擬の路線（実在の駅名だが座標は架空の直線）
def way(i,pts):return {'type':'way','id':i,'geometry':[{'lat':a,'lon':b} for a,b in pts]}
OV={'elements':[
 {'type':'relation','id':1,'tags':{'name':'JR総武線（快速）'}},
 {'type':'relation','id':2,'tags':{'name':'東京メトロ東西線'}},
 {'type':'relation','id':3,'tags':{'name':'京成本線'}},
 {'type':'node','id':91,'lat':35.700,'lon':139.985,'tags':{'name':'船橋'}},
 {'type':'node','id':92,'lat':35.700,'lon':139.960,'tags':{'name':'西船橋'}},
 way(11,[(35.700,139.990),(35.700,139.970)]),way(12,[(35.700,139.970),(35.700,139.950)]),
 way(21,[(35.700,139.960),(35.710,139.950)]),
 way(31,[(35.695,139.990),(35.695,139.950)]),
 {'type':'way','id':11},{'type':'relation','id':1},
 {'type':'way','id':12},{'type':'relation','id':1},
 {'type':'way','id':21},{'type':'relation','id':2},
 {'type':'way','id':31},{'type':'relation','id':3}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api.de' in u and 'railway' in u:return await r.fulfill(body=json.dumps(OV),content_type='application/json')
      if 'delay.json' in u:return await r.fulfill(body=json.dumps([{'name':'東西線','company':'東京メトロ'}]),content_type='application/json')
      if 'odpt:Railway' in u:return await r.fulfill(body=json.dumps([{'owl:sameAs':'odpt.Railway:X.Keisei','odpt:railwayTitle':{'ja':'京成本線'}}]),content_type='application/json')
      if 'odpt:TrainInformation' in u:return await r.fulfill(body=json.dumps([{'odpt:railway':'odpt.Railway:X.Keisei','odpt:trainInformationStatus':{'ja':'運転見合わせ'},'odpt:trainInformationText':{'ja':'人身事故のため'}}]),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({odKey:'ODK',trBig:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("__qa.setSt({gps:true,lat:35.7001,lon:139.975,trk:270,hdg:270,spd:60})")
    await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(2500)
    await pg.evaluate("__qa.setSt({gps:true,lat:35.7001,lon:139.975,trk:270,hdg:270,spd:60})")
    await pg.wait_for_timeout(6000)
    r=await pg.evaluate("__qa.rl()")
    h=await pg.evaluate("document.getElementById('trn').textContent")
    print('panel',h[-260:])
    print('OK line' if '総武線（快速）' in h else 'NG line')
    print('OK between' if '船橋 → 西船橋' in h and '次 西船橋' in h else 'NG between')
    print('OK transfer' if '乗換 西船橋' in h and '東西線 ⚠遅延' in h else 'NG transfer')
    print('OK near' if '京成本線 ⛔運転見合わせ' in h else 'NG near')
    big,mini=r['lines']
    print('OK perMap' if not big and '#ffd400' in mini and '#ff3b30' in mini and '#00b4ff' in mini else 'NG perMap',len(big),sorted(set(mini)))
    # 大地図にも出す（設定中の地図だけ切り替わる）
    await pg.evaluate("document.getElementById('t-big').click();document.querySelector('[data-wx=rail]').click()");await pg.wait_for_timeout(500)
    r=await pg.evaluate("__qa.rl()");print('OK bigOn' if r['lines'][0] and r['lines'][1] else 'NG bigOn')
    await pg.evaluate("document.getElementById('t-mini').click();document.querySelector('[data-wx=rail]').click()");await pg.wait_for_timeout(500)
    r=await pg.evaluate("__qa.rl()");print('OK miniOff' if r['lines'][0] and not r['lines'][1] else 'NG miniOff')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
