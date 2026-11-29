import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
N={'n':0}
def ac():
  N['n']+=1;k=N['n']
  return {"ac":[{"hex":"a1","flight":"JAL486  ","t":"B738","lat":35.60+0.01*k,"lon":139.90+0.02*k,"alt_baro":15000,"track":60,"gs":395},
   {"hex":"a2","flight":"XYZ123","t":"A320","lat":35.65,"lon":139.95,"alt_baro":9000,"track":180,"gs":250}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(geolocation={'latitude':35.70,'longitude':140.00},permissions=['geolocation'])
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'routeset' in u:
        body=json.loads(r.request.post_data or '{}');cs=[x['callsign'] for x in body.get('planes',[])]
        print('asked',sorted(cs))
        return await r.fulfill(body=json.dumps([{"callsign":"JAL486","_airport_codes_iata":"TAK-HND","plausible":True},{"callsign":"XYZ123","_airport_codes_iata":"unknown","plausible":False}]),content_type='application/json')
      if 'workers.dev' in u or 'adsb.lol' in u:return await r.fulfill(body=json.dumps(ac()),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(1500)
    await pg.evaluate("document.querySelectorAll('[data-wx=ac]').forEach(b=>b.click())");await pg.wait_for_timeout(5000)
    t=await pg.evaluate("[...document.querySelectorAll('.acm span')].map(s=>s.innerText)")
    print(t)
    print('OK route' if any('JAL486' in x and '高松 → 羽田' in x for x in t) else 'NG route')
    print('OK lines3' if any(x.count('\n')==2 and '高松' in x for x in t) else 'NG lines3')
    print('OK unknownHidden' if all('unknown' not in x for x in t) and any('XYZ123' in x and x.count('\n')==1 for x in t) else 'NG unknown')
    await pg.wait_for_timeout(16000)
    n=await pg.evaluate("document.querySelectorAll('.leaflet-overlay-pane path[stroke-dasharray=\"4 4\"]').length")
    print('OK trail' if n>=1 else 'NG trail',n)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
