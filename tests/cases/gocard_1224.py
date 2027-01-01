# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json,time
# 2026-12-24 総司令「早速やってみよう」（くろちゃんのおすすめ①）：よく行く目的地を1枚のカードに。今出たら何時に着くか・目的地の雨・高速と下道（押したときだけ測る）・案内
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
NOW=int(time.time()*1000);DAY=86400000
FAV=[{'id':7,'name':'娘のウチ','lat':35.60,'lon':139.90,'cat':0},{'id':8,'name':'実家','lat':35.80,'lon':140.10,'cat':0}]
def rec(i,k,n,m,lat=None):return {'id':'%d-x'%i,'k':k,'n':n,'t':NOW-i*DAY,'m':m,'h':0,'hw':0,'o':[35.70,139.98]}
TL=[rec(i,'f7','娘のウチ',40+i%3) for i in range(1,7)]+[rec(10+i,'p35.650,139.950','ジム',20) for i in range(1,3)]
S={'gapi':[],'wx':[]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.open-meteo.com/v1/forecast' in u and 'hourly=precipitation_probability,precipitation&' in u:
        S['wx'].append(u);n=len(u.split('latitude=')[1].split('&')[0].split(','));T=[time.strftime('%Y-%m-%dT%H:00',time.localtime(NOW/1000+3600*k)) for k in range(-1,24)]
        one=lambda pp:{'hourly':{'time':T,'precipitation_probability':[pp]*len(T),'precipitation':[1.2 if pp>50 else 0]*len(T)}}
        return await r.fulfill(body=json.dumps([one(80 if i==0 else 10) for i in range(n)]),content_type='application/json',headers=h)
      if '/gquota' in u:
        A={k:{'used':0,'limit':v,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')} for k,v in {'gplace':1000,'groute':5000,'gtoll':1000,'gnear':5000,'gtext':5000}.items()}
        return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
      if '/gapi' in u:
        d=json.loads(r.request.post_data);S['gapi'].append(d);k=d['kind']
        data={'routes':[{'distanceMeters':30000,'duration':'1800s','staticDuration':'1700s','travelAdvisory':{'tollInfo':{'estimatedPrice':[{'currencyCode':'JPY','units':'800'}]}}}]} if k=='gtoll' else {'routes':[{'distanceMeters':25000,'duration':'2700s','staticDuration':'2600s'}]}
        return await r.fulfill(body=json.dumps({'kind':k,'data':data,'used':1,'limit':1000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      return await r.abort()
    await pg.route('**/*',route)
    await ctx.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',JSON.stringify({gplace:true}));localStorage.setItem('cockpitnav-favs',%s);localStorage.setItem('cockpitnav-tlog',%s);sessionStorage.setItem('i',1)}"%(json.dumps(json.dumps(FAV)),json.dumps(json.dumps(TL))))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    try:await E("__qa.gqFetch&&__qa.gqFetch()")
    except Exception:pass
    await pg.wait_for_timeout(200)
    await E("document.getElementById('b-gocard').click()");await pg.wait_for_timeout(900)
    names=await E("[...document.querySelectorAll('.gocd .goh b')].map(e=>e.textContent)")
    print('OK order' if names[:3]==['娘のウチ','ジム','実家'] else 'NG order %s'%names)   # 回数の多い順、行ったことのない★は後ろ
    c0=await E("document.querySelector('.gocd').innerText")
    print('OK arrive' if '今出ると' in c0 and 'ごろ着' in c0 and '約4' in c0 and '6回の実績' in c0 else 'NG arrive %s'%c0)
    print('OK rain' if '降水確率 80%' in c0 and await E("!!document.querySelector('.gocd .gorn')") else 'NG rain %s'%c0)
    print('OK noGoogle' if len(S['gapi'])==0 else 'NG noGoogle %s'%len(S['gapi']))   # 開いただけでは Google を使わない
    print('OK wxDestOnly' if len(S['wx'])==1 and '35.70' not in S['wx'][0].split('latitude=')[1].split('&')[0] else 'NG wxDestOnly %s'%S['wx'])   # 雨は目的地の座標だけ（現在地は送らない）
    c3=await E("document.querySelectorAll('.gocd')[2].innerText")
    print('OK noHist' if 'まだ実績' in c3 else 'NG noHist %s'%c3)
    await E("document.querySelector('[data-gocmp=\"0\"]').click()");await pg.wait_for_timeout(1500)
    c0b=await E("document.querySelector('.gocd').innerText")
    print('OK measure' if '高速・有料' in c0b and '800円' in c0b and 'おすすめ' in c0b and {x['kind'] for x in S['gapi']}=={'gtoll','groute'} else 'NG measure %s %s'%(c0b,S['gapi']))
    # ★お気に入りの画面からも開ける
    await E("document.getElementById('sh-go').hidden=true;document.getElementById('sh-fav').hidden=false");await E("document.getElementById('fav-go').click()");await pg.wait_for_timeout(300)
    print('OK fromFav' if await E("!document.getElementById('sh-go').hidden&&document.getElementById('sh-fav').hidden") else 'NG fromFav')
    print('OK inMenu' if await E("!!document.querySelector('.pg [id=b-gocard]')||!!document.getElementById('b-gocard')") else 'NG inMenu')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
