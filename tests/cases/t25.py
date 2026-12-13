import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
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
    R=await pg.evaluate("""async()=>{const Q=window.__qa,o={};
      // 1. GPS精度：null・未定義・NaN・文字・負は不可（第039号）
      o.acc=[null,undefined,NaN,'10',-1,Infinity,10,50,51].map(Q.accOk);
      // 4. 形の一致：頂点の少ない道でも補間して評価・両方向
      const line=(n,dx)=>Array.from({length:n},(_,i)=>[35.70+0.1*i/(n-1),140.0+(dx||0)]);
      o.sparse=Q.ttShape(line(2),line(50));o.off=Q.ttShape(line(50),line(50,0.003));
      const half=line(50).slice(0,25);o.half=Q.ttShape(half,line(50));
      // 3. 分かれ道までの残り距離：現在地から。通過済みは null
      const P=Array.from({length:21},(_,i)=>[35.70+0.001*i,140.0]);Q.startGuide({id:'nav',name:'試験',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[20][0],lon:P[20][1]},dist:2200,dur:300,delay:0},quiet:true});
      o.gn=Q.guideN();   // 12/13 小地図にも案内の道
      const g=Q.guide(),alt={pts:P.slice(0,11).concat([[35.711,140.005],[35.712,140.01],[35.72,140.0]])};
      g.prog=2;Q.setSt({lat:P[2][0],lon:P[2][1]});o.forkAhead=Q.ttFork(g,alt);
      g.prog=15;Q.setSt({lat:P[15][0],lon:P[15][1]});o.forkPassed=Q.ttFork(g,alt);
      o.forkNone=Q.ttFork(g,{pts:P.slice(15)});
      o.kept=!!localStorage.getItem('cockpitnav-guide');Q.__g0=Q.guide().turns.length;
      Q.stopGuide();o.gn2=Q.guideN();o.cleared=!localStorage.getItem('cockpitnav-guide');
      // 12/13 スリープ後に画面が作り直されても案内を続ける
      Q.startGuide({id:'nav',name:'再開',pts:P,memo:''},false,{nav:{dest:{name:'再開',lat:P[20][0],lon:P[20][1]},dist:2200,dur:300,delay:0},quiet:true});
      const sv=localStorage.getItem('cockpitnav-guide');Q.stopGuide();localStorage.setItem('cockpitnav-guide',sv);
      o.restored=Q.guideRestore()&&!!Q.guide()&&Q.guide().r.name==='再開'&&!!Q.guide().nav;Q.stopGuide();
      // 12/14 おすすめの車線（OSRM の車線データ／無ければ今の道の車線数と曲がる向き）
      window.__vLog=[];Q.startGuide({id:'nav',name:'試験',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[20][0],lon:P[20][1]},dist:2200,dur:300,delay:0},turns:()=>[{i:10,w:'右折',road:'',lanes:[false,false,true]},{i:16,w:'左折',road:'',lanes:null}],quiet:true});
      const g2=Q.guide();g2.prog=5;g2.off=false;window.__sayUntil=0;Q.laneRec();o.lr1=Q.RI().rec;o.lv1=window.__vLog.slice();
      g2.prog=12;Q.RI().curLanes=3;window.__sayUntil=0;Q.laneRec();o.lr2=Q.RI().rec;Q.RI().curLanes=1;Q.laneRec();o.lr3=Q.RI().rec;Q.stopGuide();
      // 12/14 渋滞の場所と迂回路の道の名前を出す・地図に線
      Q.startGuide({id:'nav',name:'試験',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[20][0],lon:P[20][1]},dist:2200,dur:300,delay:0},quiet:true});
      const ref={pts:P,dur:900,traf:[{a:5,b:12,cat:'JAM',delay:420,len:780,road:'国道14号'}]},alt2={pts:P.map(p=>[p[0],p[1]+0.002]),dur:600,roads:['県道8号','市道'],closed:false};
      await Q.ttAsk(alt2,{name:'試験',lat:P[20][0],lon:P[20][1]},300,ref);o.tq=document.getElementById('ttask').innerText;o.tp=Q.ttPrevN();Q.ttAnswer(false);o.tp2=Q.ttPrevN();o.th=document.getElementById('ttask').hidden;Q.stopGuide();
      // 5. 補完：別の場所にいる2台の端末の記録を混ぜない
      const t0=Math.round(Date.parse('2026-11-27T00:00:00+09:00')/1000),a=t0+10*3600;
      const PD=[{dev:'aa',r:[a+60,35.70,140.00,30,0,null,null,0]},{dev:'aa',r:[a+120,35.70,140.00,30,0,null,null,0]},{dev:'bb',r:[a+90,35.80,140.10,30,0,null,null,0]}];
      const H=Q.bfPoints('2026-11-27',{P:PD.map(x=>x.r),PD,W:[],park:[],refs:{wx:[],dew:[]}});o.multi=H[10];
      const PD2=PD.slice(0,2),H2=Q.bfPoints('2026-11-27',{P:PD2.map(x=>x.r),PD:PD2,W:[],park:[],refs:{wx:[],dew:[]}});o.single=H2[10].pos&&H2[10].pos.basis;
      return o}""")
    print(json.dumps(R,ensure_ascii=False))
    ok=lambda n,c:print(('OK ' if c else 'NG ')+n)
    ok('acc',R['acc']==[False,False,False,False,False,False,True,True,False])
    ok('sparse',R['sparse']>=0.95);ok('offset',R['off']<=0.05);ok('bidir',0.4<=R['half']<=0.6)
    ok('forkAhead',R['forkAhead'] is not None and 700<=R['forkAhead']<=1000);ok('forkPassed',R['forkPassed'] is None);ok('forkNone',R['forkNone'] is None)
    ok('multi',R['multi']['pos'] is None and R['multi'].get('why')=='multi-device-conflict');ok('single',R['single']=='drive')
    ok('navKeep',R['kept'] and R['cleared'] and R['restored'])
    ok('jamPopup','国道14号' in R['tq'] and '0.8km' in R['tq'] and '県道8号 → 市道' in R['tq'] and R['tp']>=2 and R['tp2']==0 and R['th'])
    ok('laneRec','一番右の車線' in R['lr1'] and '3車線' in R['lr1'] and any('一番右の車線を走ってください' in x for x in R['lv1']) and '左側の車線' in R['lr2'] and R['lr3']=='')
    ok('miniRoute',R['gn'][0]>0 and R['gn'][1]==R['gn'][0] and R['gn2']==[0,0])
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
