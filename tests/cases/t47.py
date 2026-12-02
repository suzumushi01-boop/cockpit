import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 飛び方の推定：模擬の航跡（[緯度,経度,時刻,高度,向き]）から、着陸進入・離陸・待機・やり直し・上昇・降下・巡航・旋回を出せるか
JS="""(()=>{const P=__qa.acPhase,N=1e9,R={};
 const H=[35.5494,139.7798];
 // 羽田の北東12kmから羽田へ向かって降下中（南西向き 225度）
 R.app=P({lat:H[0]+0.076,lon:H[1]+0.093,alt:900,trk:225,vr:-240},[],N);
 // 羽田の南西6kmから離れる向き（225度）に上昇中
 R.dep=P({lat:H[0]-0.038,lon:H[1]-0.047,alt:1200,trk:225,vr:600},[],N);
 // 大島付近で8分間ぐるぐる（向きを45度ずつ変える）
 const O=[34.75,139.36],h=[];for(let i=0;i<12;i++){const t=N-(11-i)*40e3,ang=i*45;h.push([O[0]+0.03*Math.cos(ang*Math.PI/180),O[1]+0.03*Math.sin(ang*Math.PI/180),t,3000,(ang+90)%360])}
 R.hold=P({lat:O[0],lon:O[1],alt:3000,trk:0,vr:0},h,N);
 // 羽田の近くで300mまで下りてから上昇
 R.ga=P({lat:H[0]+0.01,lon:H[1]+0.01,alt:600,trk:340,vr:500},[[H[0]-0.03,H[1]-0.03,N-150e3,900,40],[H[0]+0.005,H[1]+0.005,N-60e3,300,340]],N);
 // 2026-12-02 総司令の報告：離陸しただけなのに着陸やり直しと言う → 地上から上がるだけなら離陸
 R.depTr=P({lat:H[0]+0.02,lon:H[1]+0.03,alt:900,trk:50,vr:600},[[H[0],H[1],N-150e3,0,50],[H[0]+0.005,H[1]+0.007,N-90e3,150,50],[H[0]+0.01,H[1]+0.015,N-50e3,450,50]],N);
 // 地上の点が無くても、先に高い所を通らずに低い所から上がるだけなら、やり直しにしない
 R.depNoGnd=P({lat:H[0]+0.02,lon:H[1]+0.03,alt:900,trk:50,vr:600},[[H[0]+0.005,H[1]+0.007,N-90e3,150,50],[H[0]+0.01,H[1]+0.015,N-50e3,450,50]],N);
 // 上昇率の情報がなくても航跡の高度から：60秒で300m下がった
 R.desc=P({lat:35.2,lon:139.0,alt:4000,trk:90},[[35.2,138.99,N-60e3,4300,90]],N);
 R.cruise=P({lat:36.5,lon:138.5,alt:11000,trk:270,vr:0},[],N);
 R.turn=P({lat:36.5,lon:138.5,alt:5000,trk:180,vr:0},[[36.5,138.5,N-60e3,5000,120]],N);
 R.gnd=P({lat:H[0],lon:H[1],alt:0,trk:0,vr:0},[],N);
 return R})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    R=await pg.evaluate(JS);print(R)
    exp={'app':'羽田へ着陸進入','dep':'羽田を離陸・上昇','hold':'上空で待機中','ga':'羽田で着陸やり直し','depTr':'羽田を離陸・上昇','depNoGnd':'羽田を離陸・上昇','desc':'降下中','cruise':'巡航','turn':'旋回中','gnd':''}
    for k,v in exp.items():print(('OK ' if R.get(k)==v else 'NG ')+k,R.get(k))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
