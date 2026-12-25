import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令のまとめ（2回目）：天気ボタンを消す・声の操作（Hey Cockpit／終わり／精度）・走行線のぶれ・メニュー分け・WXの順番と凡例・飛行機の範囲
def wx():
  n=144;import datetime
  t0=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)+datetime.timedelta(hours=9)-datetime.timedelta(hours=72)
  T=[(t0+datetime.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(n)]
  f=lambda v:[v]*n
  return {'latitude':35.68,'longitude':139.77,'hourly':{'time':T,'temperature_2m':f(12),'dew_point_2m':f(8),'relative_humidity_2m':f(70),'precipitation_probability':f(20),'precipitation':f(0.5),'wind_speed_10m':f(3),'wind_direction_10m':f(90),'wind_gusts_10m':f(5),'cloud_cover':f(50),'is_day':[1 if 6<=i%24<=17 else 0 for i in range(n)],'visibility':f(20000),'pressure_msl':f(1015),'shortwave_radiation':f(300),'apparent_temperature':f(10),'uv_index':f(3),'cape':f(100),'soil_temperature_0cm':f(9)}},T
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    W,T=wx()
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'air-quality-api' in u:return await r.fulfill(body=json.dumps({'hourly':{'time':T,'pm2_5':[12]*len(T),'dust':[40]*len(T)}}),content_type='application/json')
      if 'api.open-meteo.com/v1/forecast' in u and 'past_days=3' in u:return await r.fulfill(body=json.dumps(W),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    h=await E("['a-rain','a-dew','a-air','a-sun'].every(i=>getComputedStyle(document.getElementById(i)).display==='none')")
    print('OK wxBtnGone' if h else 'NG wxBtnGone')
    # 声：常時待ち受け。呼びかけ無しは無視・Hey Cockpit で会話開始・続けて呼びかけ無しで指示・終わりで終了
    v=await E("""(async()=>{window.__vLog=[];const q=window.__qa,clr=()=>{window.__sayUntil=0;try{speechSynthesis.cancel()}catch(e){}};
      q.onVoice(['拡大'],false);const a=__vLog.length;clr();
      q.onVoice(['Hey Cockpit'],false);const b=__vLog.slice(),s1=q.vSessOn();clr();
      q.onVoice(['かくだい','拡大'],false);const c=__vLog.slice();clr();
      q.onVoice(['終わり'],false);const s2=q.vSessOn(),d=__vLog.slice();clr();
      q.onVoice(['ねえコックピット、縮小'],false);const e=__vLog.slice();
      return{a,b,s1,c,s2,d,e,n:q.vNorm('ヘイ、コックピット')}})()""")
    ok=v['a']==0 and any('どうしましたか' in x for x in v['b']) and v['s1'] and any('拡大します' in x for x in v['c']) and not v['s2'] and any('会話を終わります' in x for x in v['d']) and any('縮小' in x for x in v['e']) and v['n']=='へいこっくぴっと'   # 2026-12-21 呼びかけだけのときは「どうしましたか？」
    print('OK voiceSession' if ok else 'NG voiceSession %s'%v)
    # 走行線：行って戻るだけのとがった点を抜く
    d=await E("__qa.despike([[35.68,139.77],[35.6805,139.77],[35.6830,139.7720],[35.6806,139.77],[35.6810,139.77]]).length")
    print('OK despike' if d==4 else 'NG despike %s'%d)
    # メニュー：クルマ・徒歩・電車に分ける
    m=await E("""(()=>{const t=[...document.querySelectorAll('.tabs button')].map(b=>b.textContent);document.querySelector('.tabs [data-pg=walk]').click();
      const w=document.querySelector('.pg[data-p=walk]');const r={t,won:w.classList.contains('on'),walk:!!w.querySelector('#b-walk'),car:!!w.querySelector('#b-car'),train:!!document.querySelector('.pg[data-p=train] #b-train'),navTrain:!!document.querySelector('.pg[data-p=nav] #b-train')};document.querySelector('.tabs [data-pg=nav]').click();return r})()""")
    print('OK menuSplit' if m['t'][:3]==['クルマ','徒歩','電車'] and m['won'] and m['walk'] and m['car'] and m['train'] and not m['navTrain'] else 'NG menuSplit %s'%m)
    # WX TREND：順番と凡例の形
    await E("document.getElementById('b-wxg').click()");await pg.wait_for_timeout(2500)
    g=await E("""(()=>{const ids=[...document.querySelectorAll('#wxg-grid .wcv')].map(e=>e.id);const leg=document.querySelector('#wc-rain').closest('.wc').querySelector('.wlg'),wl=document.querySelector('#wc-wind').closest('.wc').querySelector('.wlg');
      return{ids,bar:!!leg.querySelector('i.k-bar'),dash:!!wl.querySelector('i.k-dash'),arrow:!!wl.querySelector('i.k-arrow'),rainNoWind:!leg.querySelector('i.k-dash'),arrows:document.querySelectorAll('#wc-wind g[transform*=rotate]').length}})()""")
    want=['wc-rain','wc-wind','wc-dew','wc-hum','wc-pres']   # 12/25 以降：雨と風を分けて最初は5枚（ほかはチェックで表示）
    print('OK wxOrder' if g['ids']==want else 'NG wxOrder %s'%g['ids'])
    print('OK wxLegend' if g['bar'] and g['dash'] and g['arrow'] and g['rainNoWind'] and g['arrows']>5 else 'NG wxLegend %s'%g)
    await E("document.getElementById('b-wxg').click()")
    # 飛行機：範囲・高度の入力、ヘリの判定
    a=await E("""(()=>{const R=document.getElementById('ac-r'),A=document.getElementById('ac-alt');R.value='250';R.dispatchEvent(new Event('change'));const r1=R.value,m1=__qa.acNearM();
      R.value='15';R.dispatchEvent(new Event('change'));const m2=__qa.acNearM();A.value='3000';A.dispatchEvent(new Event('change'));
      const hi=__qa.acAltOk({alt:5000}),lo=__qa.acAltOk({alt:2000});A.value='';A.dispatchEvent(new Event('change'));
      return{r1,m1,m2,hi,lo,any:__qa.acAltOk({alt:9000}),h1:__qa.isHeli({ty:'EC35'}),h2:__qa.isHeli({cat:'A7'}),h3:__qa.isHeli({ty:'B738'})}})()""")
    print('OK acRange' if a['r1']=='46' and a['m1']==46000 and a['m2']==15000 and not a['hi'] and a['lo'] and a['any'] and a['h1'] and a['h2'] and not a['h3'] else 'NG acRange %s'%a)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
