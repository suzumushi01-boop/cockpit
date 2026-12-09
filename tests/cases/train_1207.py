import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令「電車モードを全部良くして」＋飛行機の地図範囲と読み上げ範囲を別々に
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':402,'height':874},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    hang=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'delay.json' in u:hang.append(u);return   # 返事をしない（止まらずに「取得できません」になるか）
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    await E("document.getElementById('b-train').click()");await pg.wait_for_timeout(14000)
    t=await E("document.getElementById('trn').textContent")
    print('OK delayTimeout' if '取得できません' in t and '取得中' not in t else 'NG delayTimeout %s'%t)
    # 小さい枠 ↔ 詳しい枠
    c=await E("""(()=>{const e=document.getElementById('trn');const a=e.classList.contains('big');e.querySelector('.ok').click();const b=e.classList.contains('big');e.click();return[a,b,e.classList.contains('big')]})()""")
    print('OK compact' if c==[False,True,False] else 'NG compact %s'%c)
    # 次の駅・到着予想・停車駅の並び・降りる駅のお知らせ
    g=await E("""(async()=>{window.__vLog=[];const q=window.__qa;const i=document.getElementById('tr-goal');i.value='西船橋駅';i.dispatchEvent(new Event('change',{bubbles:true}));
      q.trSet({rels:[],nx:{name:'西船橋',d:3000},at:null,pv:{name:'船橋',d:1500},tr:[],near:[],seq:[{name:'船橋',x:-1500},{name:'西船橋',x:3000},{name:'市川',x:7000}]},null);
      const a=document.getElementById('trn').textContent,s1=__vLog.slice();
      q.trSet({rels:[],nx:{name:'西船橋',d:500},at:null,pv:null,tr:[],near:[],seq:[]});const s2=__vLog.slice();
      q.trSet({rels:[],nx:{name:'西船橋',d:400},at:null,pv:null,tr:[],near:[],seq:[]});return{a,s1,s2,s3:__vLog.slice()}})()""")
    ok=('降りる駅：西船橋' in g['a'] and any('次は、降りる駅、西船橋' in x for x in g['s1']) and any('まもなく、西船橋' in x for x in g['s2']) and len(g['s3'])==len(g['s2']))
    print('OK goal' if ok else 'NG goal %s'%g)
    # 地下：GPSが切れたら推定
    u=await E("""(()=>{const q=window.__qa;q.trSet({rels:[],nx:null,tr:[],near:[],seq:[]},{rels:[],nx:{name:'市川',d:2000},pv:null,at:Date.now()-60000,spd:60,p:[0,0]});return q.trUnder()})()""")
    print('OK underground' if u and 700<u['run']<800 and u['nx'] and u['nx']['name']=='市川' else 'NG underground %s'%u)
    # 飛行機：地図に出す範囲・高度と読み上げを別々に（読み上げは地図を超えない）
    a=await E("""(()=>{const s=(id,v)=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('change'))};const q=window.__qa;
      s('ac-dr','20');s('ac-r','30');const r1=q.acNearM(),d1=q.acDispM();s('ac-dalt','4000');const da=q.acDAltOk({alt:5000}),an=q.acAltOk({alt:4500}),alt=document.getElementById('ac-alt').value;
      s('ac-dalt','');s('ac-alt','');s('ac-dr','46');s('ac-r','10');s('ac-dmin','500');const mn=[q.acDAltOk({alt:300}),q.acDAltOk({alt:0}),q.acDAltOk({alt:800})];s('ac-dmin','');return{r1,d1,da,an,alt,r2:q.acNearM(),mn,mn0:q.acDAltOk({alt:0})}})()""")
    print('OK acDisp' if a['r1']==20000 and a['d1']==20000 and not a['da'] and not a['an'] and a['alt']=='4000' and a['r2']==10000 and a['mn']==[False,False,True] and a['mn0'] else 'NG acDisp %s'%a)
    # 座る向き：進行方向が左なら、iPhone の向き−90°を地図の上に（止まっていても）
    sd=await E("""(()=>{const q=window.__qa;q.setCmp(90);const vis=!document.getElementById('seat').hidden;document.getElementById('seat-b').click();const open=!document.getElementById('seat-x').hidden;
      document.querySelector('[data-seat=l]').click();const l=q.target();document.getElementById('seat-b').click();document.querySelector('[data-seat=b]').click();const b=q.target();
      document.getElementById('seat-b').click();document.querySelector('[data-seat=auto]').click();const a=q.seatOff();return{vis,open,l,b,a,lbl:document.getElementById('seat-b').textContent}})()""")
    print('OK seat' if sd['vis'] and sd['open'] and sd['l']==0 and sd['b']==270 and sd['a'] is None and sd['lbl']=='向き 自動' else 'NG seat %s'%sd)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
