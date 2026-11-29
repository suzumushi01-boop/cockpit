import os,json,asyncio,datetime as dt
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 時刻の境界値（日本時間）：朝の記録は5時から。23:59・0:00・4:59 は朝の取得をしない日／時刻、5:00・5:01 はする
CASES=[('23:59',True),('00:00',False),('04:59',False),('05:00',True),('05:01',True)]
def jst_now():return dt.datetime.utcnow()+dt.timedelta(hours=9)
def om(u,base):
  q=parse_qs(urlparse(u).query);T=[(base-dt.timedelta(hours=24)+dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(96)];n=len(T)
  hv={k:[5.0+(i%7) for i in range(n)] for k in q['hourly'][0].split(',')};hv['time']=T;hv['is_day']=[1]*n
  D=[(base+dt.timedelta(days=i)).strftime('%Y-%m-%d') for i in range(16)];dv={}
  if 'daily' in q:
    for k in q['daily'][0].split(','):dv[k]=[(d+'T06:20' if k in('sunrise','sunset') else 3.0) for d in D]
    dv['time']=D
  return {"latitude":35.7125,"longitude":140.0125,"hourly":hv,**({"daily":dv} if dv else {})}
async def one(p,hm,want):
  real=jst_now();h,m=map(int,hm.split(':'));tgt=real.replace(hour=h,minute=m,second=0,microsecond=0)
  off=int((tgt-real).total_seconds()*1000);base=tgt.replace(minute=0)
  CLOCK="(()=>{const O=%d,D=Date;class F extends D{constructor(...a){if(a.length)super(...a);else super(D.now()+O)}static now(){return D.now()+O}};window.Date=F})()"%off
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  ctx=await b.new_context(viewport={'width':1200,'height':760},geolocation={'latitude':35.7012,'longitude':140.0034},permissions=['geolocation'])
  pg=await ctx.new_page();await pg.add_init_script(CLOCK);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));calls=[]
  async def route(r):
    u=r.request.url
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    if 'api.open-meteo.com/v1/forecast' in u:
      if 'models=' in u:calls.append(u)
      return await r.fulfill(body=json.dumps(om(u,base)),content_type='application/json')
    return await r.abort()
  await pg.route('**/*',route)
  await pg.goto('https://app/');await pg.wait_for_timeout(800)
  await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(2000)
  await pg.evaluate("document.getElementById('b-log').click()");await pg.wait_for_timeout(300)
  await pg.evaluate("const c=document.getElementById('lg-on');if(!c.checked)c.click()")
  await pg.evaluate("document.getElementById('wx-home').click();document.getElementById('wx-home').click()");await pg.wait_for_timeout(5000)
  stt=await pg.evaluate("document.getElementById('wx-st').textContent")
  clk=await pg.evaluate("new Date(Date.now()+9*3600e3).toISOString().slice(11,16)")
  got='に成功' in stt.split('今朝の記録')[1][:20] if '今朝の記録' in stt else False
  print(hm,'clock',clk,'morning',got,'calls',len(calls),'|',stt[:70])
  await b.close();return got==want,errs
async def main():
  async with async_playwright() as p:
    ok=True;E=[]
    for hm,want in CASES:
      r,e=await one(p,hm,want);ok&=r;E+=e;print('OK' if r else 'NG',hm)
    print('OK boundary' if ok else 'NG boundary');print('ERR',E[:2])
asyncio.run(main())
