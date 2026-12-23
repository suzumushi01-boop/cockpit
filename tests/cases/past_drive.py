import os,json,asyncio,time
from urllib.parse import urlparse,unquote
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-01 総司令の指定：過去の走行は大地図・小地図それぞれで ON/OFF、7日以内＝緑の実線・1か月以内＝緑の点線・1年以内＝薄い青、縦向きのときは残さない、2台の iPhone を合わせる
DAY=86400000;NOW=int(time.time()*1000)
def trip(i,age,lat):return {'id':NOW-age-i,'start':NOW-age-600000,'end':NOW-age,'dist':3000,'keep':False,'show':True,'pts':[[lat,139.90+0.001*k] for k in range(30)]}
S={'put':[],'files':{}}
M=time.strftime('%Y-%m',time.gmtime((NOW+9*3600000)/1000))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':874,'height':402});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;m=r.request.method
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u and '/log/trk' in u:
        pth=unquote(urlparse(u).path.split('root:',1)[1])
        if pth.endswith(':/children'):return await r.fulfill(body=json.dumps({'value':[{'name':n.split('/')[-1]} for n in S['files']]}),content_type='application/json')
        f=pth[:-len(':/content')]
        if m=='PUT':S['put'].append(f);S['files'][f]=r.request.post_data;return await r.fulfill(status=201,body='{}',content_type='application/json')
        return await r.fulfill(body=S['files'][f],content_type='application/json') if f in S['files'] else await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("__qa.setPref({pastEver:false})")   # 2026-12-24 から既定は「ずっと残す」。ここでは日数で消える前の動きを確かめる
    T=[trip(1,2*DAY,35.70),trip(2,15*DAY,35.71),trip(3,200*DAY,35.72),trip(4,400*DAY,35.73)]
    await E("T=>__qa.setTrips(T)",T);st=await E("__qa.pastStyles()")
    big=st[0];print('OK ageStyles' if len(big)==3 and big[2]==['#10d8a0','',3.5] and big[1][0]=='#10d8a0' and big[1][1] and big[0][0]=='#8fd3ff' else 'NG ageStyles %s'%big)
    await E("document.getElementById('b-past').click()");c=await E("__qa.pastCount()");lb=await E("document.getElementById('b-past').textContent")
    print('OK toggleBigOnly' if c==[0,3] and '大地図' in lb and 'OFF' in lb else 'NG toggleBigOnly %s %s'%(c,lb))
    await E("document.getElementById('t-mini').click()");await E("document.getElementById('b-past').click()");c2=await E("__qa.pastCount()")
    await E("document.getElementById('t-big').click()");await E("document.getElementById('b-past').click()");c3=await E("__qa.pastCount()")
    print('OK toggleMini' if c2==[0,0] and c3==[3,0] else 'NG toggleMini %s %s'%(c2,c3))
    dev=await E("__qa.pref().devId")
    await E("A=>__qa.setArc(A)",[{'k':'zz99:1','e':NOW-3*DAY,'p':[[35.75,139.9],[35.75,139.95]]},{'k':dev+':'+str(T[0]['id']),'e':T[0]['end'],'p':T[0]['pts']}])
    print('OK mergeDevices' if (await E("__qa.pastCount()"))==[4,0] else 'NG mergeDevices %s'%await E("__qa.pastCount()"))   # ほかの端末の1本が増え、自分と同じ走行は重ねない
    # 横向きは記録、縦向きは記録しない
    n0=await E("__qa.pastAll().length")
    async def drive(lat0):
      for i in range(4):await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:%f,longitude:139.80,accuracy:5,altitude:10,speed:10,heading:0}})"%(lat0+0.001*i));await pg.wait_for_timeout(50)
    await E("__qa.setTrips([])");await drive(35.60);land=await E("JSON.parse(JSON.stringify(window.__qa.pastAll().length))");tl=await E("(()=>{try{return trips.length}catch(e){return -1}})()")
    await pg.set_viewport_size({'width':402,'height':874});await pg.wait_for_timeout(500)
    await E("__qa.setTrips([])");await drive(35.62);por=await E("__qa.pastCount()")
    await E("__qa.setPref({recPortrait:true})");await drive(35.64)
    print('OK noRecPortrait' if por==[2,0] else 'NG noRecPortrait %s'%por)   # OneDrive から読んだ2本だけ（縦向きの走行は残らない）
    await pg.set_viewport_size({'width':874,'height':402});await pg.wait_for_timeout(500)
    # OneDrive：自分の月別ファイルに間引いて送り、前からある走行は残す。ほかの端末のファイルも読む
    S['files']['/Apps/CockpitNav/log/trk/%s-%s.json'%(M,dev)]=json.dumps({'app':'cockpit-nav-trk','ver':1,'dev':dev,'month':M,'trips':{'old1':{'s':1,'e':int(NOW/1000)-20*86400,'d':1,'p':[[35.8,139.8],[35.8,139.81]]}}})
    S['files']['/Apps/CockpitNav/log/trk/%s-zz99.json'%M]=json.dumps({'app':'cockpit-nav-trk','ver':1,'dev':'zz99','month':M,'trips':{'9':{'s':1,'e':int(NOW/1000)-86400,'d':1,'p':[[35.9,139.8],[35.9,139.81]]}}})
    T2=[trip(1,60000,35.70)]   # 今月の走行（さっき走り終えた）
    await E("T=>__qa.setTrips(T)",T2);await E("window.__odTest({tk:async()=>'TK',acct:{username:'x'}})");await E("__qa.arcSync()")
    mine=json.loads(S['files']['/Apps/CockpitNav/log/trk/%s-%s.json'%(M,dev)])
    tid=str(T2[0]['id']);print('OK uploadSimplified' if tid in mine['trips'] and 'old1' in mine['trips'] and len(mine['trips'][tid]['p'])==2 else 'NG uploadSimplified %s'%list(mine['trips']))   # 直線30点は端の2点に間引く
    print('OK readOthers' if (await E("__qa.pastCount()"))[0]==3 else 'NG readOthers %s'%await E("__qa.pastCount()"))   # 自分の今の1本＋OneDriveの古い1本＋ほかの端末の1本
    n=len(S['put']);await E("__qa.arcSync()");print('OK noResend' if len(S['put'])==n else 'NG noResend')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
