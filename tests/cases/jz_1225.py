# 無料枠の月は太平洋時間（アプリの ptMonth と同じ。日本の1日の夕方まではまだ前の月）
import os,asyncio,json,time,base64
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAAABJRU5ErkJggg==')
# 2026-12-25 総司令【依頼】交差点の手前だけ自動で詳細表示にする：近づく→詳細／過ぎる→元通り／無料枠切れでも止まらない
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/gquota' in u:
        mo=__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m');A={k:{'used':0,'limit':v,'month':mo} for k,v in {'gplace':1000,'gtile':100000,'etile':2000000}.items()};A['etile']['used']=S['eused'];A['gtile']['used']=S['gused']
        return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
      if '/etile/' in u or '/gtile/' in u:return await r.fulfill(body=PNG,content_type='image/png',headers=h)
      return await r.abort()
    S={'eused':0,'gused':0}
    await pg.route('**/*',route)
    pref={'eTiles':True,'gTiles':True,'v':{'big':{'base':'標準','z':16,'wx':{}},'mini':{'base':'標準','z':12,'wx':{}}}}
    await ctx.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',%s);sessionStorage.setItem('i',1)}"%json.dumps(json.dumps(pref,ensure_ascii=False)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:140.0,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(300)
    try:await E("__qa.gqFetch()")
    except Exception:pass
    # 南北の道（約110mおき）。10番目で右折（車線の案内あり＝ややこしい）、16番目で左折（ただの交差点）
    await E("""(()=>{const Q=__qa,P=Array.from({length:31},(_,i)=>[35.70+0.001*i,140.0]);window.__P=P;
      Q.startGuide({id:'nav',name:'試験',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[30][0],lon:P[30][1]},dist:3300,dur:400,delay:0},turns:()=>[{i:10,w:'右方向',road:'',lanes:[false,true],nb:4,nx:0},{i:22,w:'左方向',road:'',lanes:null,nb:4,nx:0}],quiet:true})})()""")
    async def at(i):
      await E("i=>{const P=window.__P,a=P[Math.floor(i)],b=P[Math.min(P.length-1,Math.floor(i)+1)],f=i-Math.floor(i);const g=__qa.guide();if(g)g.prog=Math.max(0,Math.floor(i)-1);__qa.setSt({lat:a[0]+(b[0]-a[0])*f,lon:a[1]+(b[1]-a[1])*f,acc:5,spd:window.__spd||30,trk:0,gps:true});__qa.guideTick()}",i);await pg.wait_for_timeout(120)
    st=lambda:E("[__qa.JZ.on,__qa.pref().v.big.base,__qa.bigM().getZoom()]")
    await at(3);a=await st()                 # 曲がる所まで約770m：まだ
    await at(7.5);b2=await st()              # 約280m：詳細へ
    await at(10.5);c=await st()              # 過ぎて約55m：まだ詳細
    await at(11.2);d=await st()              # 過ぎて約130m：元に戻す
    print('OK farNo' if a[0]==False and a[1]=='標準' else 'NG farNo %s'%a)
    print('OK nearOn' if b2[0] and b2[1]=='写真くっきり（Esri）' and b2[2]>=18 else 'NG nearOn %s'%b2)
    print('OK keepUntil100' if c[0] and c[1]=='写真くっきり（Esri）' else 'NG keepUntil100 %s'%c)
    print('OK backAfter' if not d[0] and d[1]=='標準' and abs(d[2]-16)<0.6 else 'NG backAfter %s'%d)
    # 戻した直後（20秒以内）は次の曲がる所でも切り替えない → 20秒たてば、ただの曲がる所でも切り替える
    await at(19.5);e0=await st();await E("__qa.JZ.offAt=0");await at(19.6);e=await st()
    print('OK cooldown' if not e0[0] and e0[1]=='標準' else 'NG cooldown %s'%e0)
    print('OK everyTurn' if e[0] and e[1]=='写真くっきり（Esri）' else 'NG everyTurn %s'%e)
    # 時速10km以下（渋滞）のあいだは、過ぎても戻さない
    await E("window.__spd=8");await at(23.5);sl=await st();await E("window.__spd=30");await at(23.6);sl2=await st()
    print('OK slowKeep' if sl[0] and not sl2[0] and sl2[1]=='標準' else 'NG slowKeep %s %s'%(sl,sl2))
    # 無料枠：Esri の残りが1割を切っていたら Google、両方なら国土地理院
    S['eused']=1900000;await E("__qa.gqFetch()");await pg.wait_for_timeout(300)
    pk1=await E("__qa.photoPick()")
    S['gused']=95000;await E("__qa.gqFetch()");await pg.wait_for_timeout(300);pk2=await E("__qa.photoPick()")
    S['eused']=0;S['gused']=0;await E("mo=>{__qa.GQ().all=Object.assign(__qa.GQ().all||{},{etile:{used:0,limit:2000000,month:mo},gtile:{used:0,limit:100000,month:mo}})}",__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m'))
    print('OK quota' if pk1=='Google 航空写真' and pk2=='写真くっきり' else 'NG quota %s %s'%(pk1,pk2))
    # 案内を終えたら元に戻す（拡大中に終了）
    await E("""(()=>{const Q=__qa,P=window.__P;Q.stopGuide();Q.startGuide({id:'nav',name:'試験2',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[30][0],lon:P[30][1]},dist:3300,dur:400,delay:0},turns:()=>[{i:10,w:'右方向',road:'',lanes:null,nb:6,nx:0}],quiet:true})})()""")
    await E("__qa.JZ.offAt=0");await at(7.5);f=await st();await E("__qa.stopGuide()");await pg.wait_for_timeout(200);g=await st()
    print('OK stopBack' if f[0] and f[1]=='写真くっきり（Esri）' and not g[0] and g[1]=='標準' else 'NG stopBack %s %s'%(f,g))
    # 写真が出せない（使い切り）と切り替わっても止まらない
    await E("""(()=>{const Q=__qa,P=window.__P;Q.startGuide({id:'nav',name:'試験3',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[30][0],lon:P[30][1]},dist:3300,dur:400,delay:0},turns:()=>[{i:10,w:'右方向',road:'',lanes:null,nb:4,nx:2}],quiet:true})})()""")
    S['eused']=0;S['gused']=0;await E("mo=>{__qa.GQ().all=Object.assign(__qa.GQ().all||{},{etile:{used:0,limit:2000000,month:mo},gtile:{used:0,limit:100000,month:mo}})}",__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m'))
    await E("__qa.JZ.offAt=0");await at(7.5);h1=await st();await E("__qa.photoFall('写真くっきり（Esri）')");await pg.wait_for_timeout(200);h2=await st()
    await at(11.3);h3=await st();pk3=await E("__qa.photoPick()")
    print('OK fallSafe' if h1[1]=='写真くっきり（Esri）' and h2[1]=='写真くっきり' and not h3[0] and h3[1]=='標準' and pk3=='Google 航空写真' else 'NG fallSafe %s %s %s %s'%(h1,h2,h3,pk3))
    # 曲がる所が続く（220m おき）：戻さずにそのまま次へ
    await E("""(()=>{const Q=__qa,P=window.__P;Q.stopGuide();Q.JZ.offAt=0;Q.startGuide({id:'nav',name:'連続',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[30][0],lon:P[30][1]},dist:3300,dur:400,delay:0},turns:()=>[{i:10,w:'右方向',road:''},{i:12,w:'左方向',road:''}],quiet:true})})()""")
    await at(7.5);await at(11.1);k1=await st();n1=await E("__qa.JZ.n");await at(13.1);k2=await st()
    print('OK chain' if k1[0] and k1[1]=='Google 航空写真' and not k2[0] and k2[1]=='標準' else 'NG chain %s %s'%(k1,k2))
    await E("__qa.stopGuide();__qa.JZ.offAt=0")
    # 案内なし：信号のある交差点の手前300mで拡大、100m過ぎたら戻す。歩行者用の信号では切り替えない
    await E("(()=>{const P=window.__P;__qa.SIG.pts=[{la:P[10][0],lo:P[10][1],ped:false,snd:false,nm:'試験'},{la:P[5][0],lo:P[5][1],ped:true,snd:false,nm:''}]})()")
    async def fr(i):
      await E("i=>{const P=window.__P,a=P[Math.floor(i)],b=P[Math.min(P.length-1,Math.floor(i)+1)],f=i-Math.floor(i);__qa.setSt({lat:a[0]+(b[0]-a[0])*f,lon:a[1]+(b[1]-a[1])*f,acc:5,spd:30,trk:0,hdg:0,gps:true});__qa.jzFree()}",i);await pg.wait_for_timeout(120)
    for _ in range(12):   # 12/25：位置はなめらかにする処理を通るので、遠くへ飛ばした直後は途中の位置になる（前の手順の13番目付近→2番目の途中で信号の手前に入り不安定だった）。2番目に落ち着くまでそろえる
      await E("__qa.jzOff();__qa.JZ.offAt=0");await fr(2)
      if await E("Math.abs(__qa.stQ.lat-window.__P[2][0])<0.0002"):break
    for _ in range(10):   # 12/27：CI でまだ前の手順の拡大が残ることがあった。元に戻ったのを確かめてから始める
      await E("__qa.jzOff();__qa.JZ.offAt=0");await fr(2);f0=await st()
      if not f0[0]:break
      await pg.wait_for_timeout(400)
    #   # 12/25：CI で前の手順の名残りが1秒ごとの見張りに拾われて不安定だったので、間をあけて2回そろえる
    await fr(7.5);f1=await st();await fr(10.5);f2=await st();await fr(11.2);f3=await st()
    print('OK freeSig' if not f0[0] and f1[0] and f1[1]=='Google 航空写真' and f2[0] and not f3[0] and f3[1]=='標準' else 'NG freeSig %s %s %s %s'%(f0,f1,f2,f3))
    await E("__qa.SIG.pts=[];__qa.JZ.offAt=0")
    s1=await E("document.getElementById('jz-on').checked")
    # オンオフ：メニューのボタンで切れる。オフなら近づいても切り替えない
    await E("document.getElementById('b-jz').click()");lb=await E("document.getElementById('b-jz').textContent")
    await E("""(()=>{const Q=__qa,P=window.__P;Q.stopGuide();Q.startGuide({id:'nav',name:'試験4',pts:P,memo:''},false,{nav:{dest:{name:'試験',lat:P[30][0],lon:P[30][1]},dist:3300,dur:400,delay:0},turns:()=>[{i:10,w:'右方向',road:'',lanes:null,nb:6,nx:0}],quiet:true})})()""")
    await E("__qa.JZ.offAt=0");await at(7.5);o=await st();s2=await E("document.getElementById('jz-on').checked")
    await E("document.getElementById('b-jz').click()");lb2=await E("document.getElementById('b-jz').textContent")
    print('OK onoff' if s1 and not s2 and lb.endswith('OFF') and lb2.endswith('ON') and not o[0] and o[1]=='標準' else 'NG onoff %s %s %s %s %s'%(s1,s2,lb,lb2,o))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
