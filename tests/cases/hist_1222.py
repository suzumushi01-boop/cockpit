import os,asyncio,json,time
# 2026-12-22 総司令「娘のウチとか馴染みのある目的地が頻度が高いから、データは過去30回分蓄積しよう。運行予定を出す時に過去事例を見て考える。
#   時間とか曜日とか平日とか休日とか、アルゴリズムを調べて」「50回貯めた方が良ければそうしよう」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
FAV=[{'id':5,'name':'娘のウチ','lat':35.60,'lon':139.90,'cat':0}]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',JSON.stringify({gplace:false}));localStorage.setItem('cockpitnav-favs',%s);sessionStorage.setItem('i',1)}"%json.dumps(json.dumps(FAV)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    # 祝日・休日型
    r=await E("['2026-01-12','2026-03-20','2026-05-06','2026-09-22','2027-03-22','2026-12-22','2026-12-30','2026-08-14'].map(s=>{const[y,m,d]=s.split('-').map(Number);const t=new Date(y,m-1,d,10);return [__qa.jpHol(t),__qa.dayOff(t.getTime())]})")
    print('OK holidays' if r==[[True,1],[True,1],[True,1],[True,1],[True,1],[False,0],[False,1],[False,1]] else 'NG holidays %s'%r)
    # 着いたら残す（★ごと・高速を使ったか）
    await E("__qa.tlRec({dest:{name:'娘の家',lat:35.6005,lon:139.9003},t0:Date.now()-42*60000,o:[35.70,139.98],vmax:96})")
    r=await E("__qa.tlAll()")
    print('OK record' if len(r)==1 and r[0]['k']=='f5' and r[0]['n']=='娘のウチ' and r[0]['m']==42 and r[0]['hw']==1 and r[0]['o']==[35.7,139.98] else 'NG record %s'%r)
    # 近すぎる・短すぎる運行は残さない
    await E("__qa.tlRec({dest:{name:'近所',lat:35.7001,lon:139.9801},t0:Date.now()-10*60000,o:[35.70,139.98]});__qa.tlRec({dest:{name:'x',lat:35.6,lon:139.9},t0:Date.now()-60000,o:[35.70,139.98]})")
    print('OK skip' if await E("__qa.tlAll().length")==1 else 'NG skip')
    # 50回まで
    await E("""(()=>{const A=[];for(let i=0;i<60;i++)A.push({id:'z'+i,k:'pz',n:'z',t:Date.now()-i*DAY0,m:30,h:0,hw:0});__qa.tlPut(A)})()""".replace('DAY0','86400000'))
    r=await E("__qa.tlAll().filter(r=>r.k==='pz').length")
    print('OK cap50' if r==50 else 'NG cap50 %s'%r)
    # 予想：平日8時は約50分、10時台は約35分、休日は約70分
    await E("""(()=>{const A=__qa.tlAll().filter(r=>r.k!=='pz');const wk=(dd,h)=>{const d=new Date();d.setDate(d.getDate()-dd);while(__qa.dayOff(d.getTime()))d.setDate(d.getDate()-1);d.setHours(h,5,0,0);return d.getTime()};
      const hd=(dd,h)=>{const d=new Date();d.setDate(d.getDate()-dd);while(!__qa.dayOff(d.getTime()))d.setDate(d.getDate()-1);d.setHours(h,0,0,0);return d.getTime()};
      let i=0;for(const[dd,h,m]of[[3,8,48],[10,8,52],[17,8,50],[24,8,55],[5,10,34],[12,10,36],[19,10,35]])A.push({id:'w'+(i++),k:'f5',n:'娘のウチ',t:wk(dd,h),m,h:0,hw:0,o:[35.7,139.98]});
      for(const[dd,m]of[[2,70],[9,72],[16,68]])A.push({id:'h'+(i++),k:'f5',n:'娘のウチ',t:hd(dd,9),m,h:1,hw:0,o:[35.7,139.98]});__qa.tlPut(A)})()""")
    r=await E("""(()=>{const nx=(off,h)=>{const d=new Date();d.setDate(d.getDate()+1);while(__qa.dayOff(d.getTime())!==off)d.setDate(d.getDate()+1);d.setHours(h,0,0,0);return d.getTime()};
      const a=__qa.tlPredict({lat:35.60,lon:139.90},{lat:35.70,lon:139.98},nx(0,8)),b=__qa.tlPredict({lat:35.60,lon:139.90},{lat:35.70,lon:139.98},nx(1,9));return[a.med,a.p80,a.bestH&&a.bestH.h,a.bestH&&a.bestH.m,a.off,b.med,b.off,a.n]})()""")
    ok=r[0] in (48,50,52) and r[1]>=r[0] and r[2]==10 and r[3]==35 and r[4]==0 and r[5] in (68,70,72) and r[6]==1 and r[7]==10
    print('OK predict' if ok else 'NG predict %s'%r)
    # 出発地が大きく違う回は使わない
    r=await E("__qa.tlPredict({lat:35.60,lon:139.90},{lat:34.0,lon:135.0},Date.now()).n")
    print('OK origin' if r==0 else 'NG origin %s'%r)
    # 運行予定の一覧とレポートに出す
    await E("""(()=>{const d=new Date();d.setDate(d.getDate()+1);while(__qa.dayOff(d.getTime()))d.setDate(d.getDate()+1);const ds=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
      localStorage.setItem('cockpitnav-plans',JSON.stringify([{id:9,kind:'car',date:ds,time:'08:00',title:'娘のウチへ',stops:[{name:'娘のウチ',lat:35.60,lon:139.90}],from:null}]))})()""")
    await E("document.getElementById('b-plan').click()");await pg.wait_for_timeout(200)
    t=await E("document.getElementById('pl-list').textContent")
    print('OK planRow' if '📒 いつも約' in t and '混んだ日' in t else 'NG planRow %s'%t[-200:])
    await E("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(800)
    t=await E("document.getElementById('prep-body').textContent")
    print('OK report' if '過去の実績（平日・似た' in t and '10時台に出ると約35分' in t else 'NG report %s'%t[:400])
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
