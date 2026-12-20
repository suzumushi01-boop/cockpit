import os,asyncio,json
# 2026-12-21 総司令「横断歩道のアラートが鳴り止まない。進行方向（今の道の直進）だけ。ナビのときは曲がった先も。100m手前のみ」
#   「アラートが出ない横断歩道は🚸で後から登録。予め登録されたものも表示（オンオフ）」「走行履歴の線をエメラルド等に、色・線・太さ・定義を設定で」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
LON=139.98310
# 北へ進む。A：同じ道の先 約89m。B：横の道（東へ約45m・先 約89m）。C：同じ道の先 約200m
EL={"elements":[{"type":"node","id":1,"lat":35.69480,"lon":LON,"tags":{"highway":"crossing","crossing":"uncontrolled"}},
 {"type":"node","id":2,"lat":35.69480,"lon":LON+0.0005,"tags":{"highway":"crossing","crossing":"uncontrolled"}},
 {"type":"node","id":3,"lat":35.69580,"lon":LON,"tags":{"highway":"crossing","crossing":"uncontrolled"}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/ovp?' in u and 'crossing' in u:return await r.fulfill(body=json.dumps(EL),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if '/ovp?' in u or 'interpreter' in u:return await r.fulfill(body='{"elements":[]}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("__qa.xwLoad(true)");await pg.wait_for_timeout(800)
    chk="(a)=>{const st=__qa.stQ;st.spd=40;st.trk=a[2];st.lat=a[0];st.lon=a[1];st.gps=true;__qa.xwC.last=0;window.__vLog=[];const m=__qa.xwCheck();return [m,__vLog.filter(x=>x.startsWith('ja:')).join('|')]}"
    r1=await E(chk,[35.6940,LON,0])
    r2=await E(chk,[35.6940,LON,0])
    print('OK straightOnly' if r1[0]==100 and '100メートル' in r1[1] and r2[0] is None else 'NG straightOnly %s %s'%(r1,r2))
    # 同じ道の先（C）は、近づいたときに1回だけ（3回鳴らない）
    seq=[]
    for la in [35.6960-0.0018,35.6960-0.0009,35.6960-0.0005]:
      r=await E(chk,[la,LON,0]);seq.append(r[0])
    print('OK oncePerSpot' if seq==[None,100,None] else 'NG oncePerSpot %s'%seq)
    # 横の道のBは、直進の向きのときは言わない。東へ曲がって向きが変わったら、曲がってから言う
    await E("__qa.xwC.said={}")
    r=await E(chk,[35.6940,LON+0.0005-0.0009,0])   # Bの南西：北向きだと B は横にずれた先（約80m東）
    await E("__qa.xwC.said={'35.6948,139.9831':{t:Date.now(),s:100}}")   # 同じ緯度のAは言い終えたことにする
    r3=await E(chk,[35.69480,LON+0.0005-0.0010,90])  # 東へ曲がった後：Bは真正面 約90m
    print('OK turnThenSay' if r[0] is None and r3[0]==100 else 'NG turnThenSay %s %s'%(r,r3))
    # ナビで案内中：ルートが東へ曲がる。曲がった先のBも、ルートの先 110m 以内なら曲がる前に知らせる
    await E("__qa.setGuide({P:[[35.6940,139.9831],[35.6948,139.9831],[35.6948,139.9841]],cum:[0,89,179],prog:0});__qa.xwC.said={'35.6948,139.9831':{t:Date.now(),s:100}}")
    n1=await E(chk,[35.6940,LON,0])
    await E("__qa.setGuide({P:[[35.6943,139.9831],[35.6948,139.9831],[35.6948,139.9841]],cum:[0,56,146],prog:0})")
    n2=await E(chk,[35.6943,LON,0])
    await E("__qa.setGuide(null)")
    print('OK navTurn' if n1[0] is None and n2[0]==100 else 'NG navTurn %s %s'%(n1,n2))
    # 🚸 登録：長押しの地点ダイアログから登録・同期データに入る・表示ON/OFF
    await E("__qa.xwC.said={}")
    n0=await E("__qa.xwPts().length")
    await E("__qa.xwuAdd(35.6950,139.9840)")
    r=await E("(()=>{const d=JSON.parse(localStorage.getItem('cockpitnav-xwu')||'[]');return [d.length,__qa.xwPts().length,!!__qa.xwuNear(35.69501,139.98401)]})()")
    print('OK userAdd' if r[0]==1 and r[1]==n0+1 and r[2] else 'NG userAdd %s %s'%(n0,r))
    await E("__qa.setBig&&__qa.setBig({z:17})");await pg.wait_for_timeout(500);await E("__qa.xwDraw()")
    c1=await E("[document.querySelectorAll('#nd .xwm').length,document.querySelectorAll('#nd .xwm.xwu').length]")
    await E("document.getElementById('b-xwshow').click()");await pg.wait_for_timeout(200)
    c2=await E("[document.querySelectorAll('#nd .xwm').length,document.getElementById('b-xwshow').textContent]")
    print('OK showToggle' if c1[0]>=3 and c1[1]==1 and c2==[0,'🚸 表示 OFF'] else 'NG showToggle %s %s'%(c1,c2))
    # 走行履歴の線：初めはエメラルド、設定で黄色・破線・太さ5・定義（10日）
    s0=await E("__qa.pastStyle(86400000,false,false)")
    await E("(()=>{const q=s=>document.querySelector(s);const set=(sel,v)=>{const e=q(sel);e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))};set('#pastdef select[data-pd=\"0\"][data-k=\"c\"]','#ffd400');set('#pastdef select[data-pd=\"0\"][data-k=\"t\"]','dash');set('#pastdef select[data-pd=\"0\"][data-k=\"w\"]','5');set('#pastdef input[data-pd=\"0\"][data-k=\"d\"]','10')})()")
    s1=await E("__qa.pastStyle(9*86400000,false,false)")
    print('OK pastDef' if s0['color']=='#10d8a0' and s1['color']=='#ffd400' and s1['weight']==5 and s1.get('dashArray') else 'NG pastDef %s %s'%(s0,s1))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
