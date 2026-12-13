import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-11 総司令「信号がわかるといいな」：地図に信号（🚦）と信号のある横断歩道（🚶）。拡大したときだけ。歩いているときは進む向きの信号までの距離
OV={'elements':[{'type':'node','id':1,'lat':35.6950,'lon':139.9830,'tags':{'highway':'traffic_signals'}},
 {'type':'node','id':2,'lat':35.6945,'lon':139.9832,'tags':{'highway':'crossing','crossing':'traffic_signals','traffic_signals:sound':'yes'}},
 {'type':'node','id':3,'lat':35.6900,'lon':139.9830,'tags':{'highway':'traffic_signals'}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    SQ=[];KQ=[];FAIL1=[0];RM=[0];HT=[0];WK=[0];WQ=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'workers.dev/ovp' in u:
        WQ.append(u)
        if WK[0]:return await r.fulfill(body=json.dumps({'src':'x','elements':OV['elements']}),content_type='application/json')
        return await r.fulfill(status=502,body='{}',content_type='application/json')
      if 'overpass-api.de' in u and 'traffic_signals' in u:
        if FAIL1[0]:FAIL1[0]-=1;return await r.fulfill(status=429,body='busy')
        if HT[0]:return await r.fulfill(body='<html><body>Too busy, try later</body></html>',content_type='text/html')
        if RM[0]:return await r.fulfill(body=json.dumps({'elements':[],'remark':'runtime error: Query timed out in "query" at line 1 after 26 seconds.'}),content_type='application/json')
        SQ.append(u);return await r.fulfill(body=json.dumps(OV),content_type='application/json')
      if 'overpass.kumi.systems' in u and 'traffic_signals' in u and RM[0]:return await r.fulfill(body=json.dumps({'elements':[],'remark':'runtime error: Query timed out'}),content_type='application/json')
      if 'overpass.kumi.systems' in u and 'traffic_signals' in u:KQ.append(u);return await r.fulfill(body=json.dumps(OV),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({walk:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    G="__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.6940,longitude:139.9831,accuracy:5,altitude:5,speed:1.3,heading:0}});__qa.setSt({trk:0,hdg:0,spd:5})"
    await pg.evaluate(G);await pg.wait_for_timeout(7000);await pg.evaluate(G);await pg.wait_for_timeout(6000)
    n=await pg.evaluate("document.querySelectorAll('#map .sigm').length")
    print('OK markers' if n>=2 else 'NG markers %s'%n)
    print('OK ped' if await pg.evaluate("document.querySelectorAll('#map .sigm.ped').length")>=1 else 'NG ped')
    t=await pg.evaluate("document.getElementById('signx').hidden?'':document.getElementById('signx').textContent")
    print('OK next' if '横断歩道' in t and '音響' in t else 'NG next %s'%t)
    await pg.evaluate("document.getElementById('b-sig').click()");await pg.wait_for_timeout(400)
    n2=await pg.evaluate("document.querySelectorAll('#map .sigm').length");lab=await pg.evaluate("document.getElementById('b-sig').textContent")
    print('OK off' if n2==0 and lab=='信号 OFF' and await pg.evaluate("document.getElementById('signx').hidden") else 'NG off %s %s'%(n2,lab))
    # 地図タブにも同じ信号ボタン（押すと両方の表示がそろう）
    px=await pg.evaluate("""(()=>{const b=document.querySelector('.pg[data-p=map] [data-px=b-sig]');const a=b.textContent;b.click();const r={a,b:b.textContent,w:document.getElementById('b-sig').textContent};b.click();return r})()""")
    print('OK sigMapTab' if px['a']!=px['b'] and px['b']==px['w'] else 'NG sigMapTab %s'%px)
    # 12/12：GPS の場所ではなく大地図の真ん中の周りを取る／混んでいたら別のサーバー
    import urllib.parse as up
    FAIL1[0]=2;await pg.evaluate("__qa.poiMap().setView([35.7300,139.9000],16,{animate:false});__qa.brwOn()");await pg.wait_for_timeout(200)
    await pg.evaluate("(()=>{const b=document.getElementById('b-sig');if(b.textContent.includes('OFF'))b.click();else{b.click();b.click()}})()");await pg.wait_for_timeout(14000)
    q=' '.join(up.unquote(x) for x in SQ+KQ)
    print('OK sigCenter' if '(35.7' in q and ',139.9' in q and KQ else 'NG sigCenter %s'%q[:200])
    # 12/13：取ったマスは端末にしまう（同じ場所は取り直さない）
    n0=len(SQ)+len(KQ);await pg.evaluate("(()=>{const b=document.getElementById('b-sig');b.click();b.click()})()");await pg.wait_for_timeout(1500)
    ck=await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('cnsig2')||'{}')).length")
    print('OK sigCache' if len(SQ)+len(KQ)==n0 and ck>0 else 'NG sigCache %s %s %s'%(n0,len(SQ)+len(KQ),ck))
    # 12/13：「打ち切り」の注意書き付きの空っぽの返事は、しまわない
    RM[0]=1;await pg.evaluate("localStorage.removeItem('cnsig2');__qa.poiMap().panTo([35.8000,139.8000],{animate:false})");await pg.wait_for_timeout(200)
    await pg.evaluate("(()=>{const b=document.getElementById('b-sig');b.click();b.click()})()");await pg.wait_for_timeout(3000)
    st=await pg.evaluate("[document.getElementById('b-sig').textContent,Object.keys(JSON.parse(localStorage.getItem('cnsig2')||'{}')).length]")
    print('OK sigRemark' if '✕' in st[0] and st[1]==0 else 'NG sigRemark %s'%st)
    # 12/13：JSON でない返事（お知らせページ）なら次のサーバーへ
    RM[0]=0;HT[0]=1;k0=len(KQ);await pg.evaluate("localStorage.removeItem('cnsig2');__qa.poiMap().panTo([35.8500,139.8500],{animate:false})");await pg.wait_for_timeout(200)
    await pg.evaluate("(()=>{const b=document.getElementById('b-sig');b.click();b.click()})()");await pg.wait_for_timeout(3000)
    lb=await pg.evaluate("document.getElementById('b-sig').textContent")
    print('OK sigHtml' if len(KQ)>k0 and '✕' not in lb else 'NG sigHtml %s %s'%(lb,len(KQ)-k0))
    # 12/13：自前の中継（worker）が返してくれたら公開サーバーには聞かない
    HT[0]=0;WK[0]=1;n0=len(SQ)+len(KQ);await pg.evaluate("localStorage.removeItem('cnsig2');__qa.poiMap().panTo([35.6940,139.9831],{animate:false})");await pg.wait_for_timeout(200)
    await pg.evaluate("(()=>{const b=document.getElementById('b-sig');b.click();b.click()})()");await pg.wait_for_timeout(2500)
    lb=await pg.evaluate("document.getElementById('b-sig').textContent")
    print('OK sigWorker' if WQ and len(SQ)+len(KQ)==n0 and '✕' not in lb else 'NG sigWorker %s %s %s'%(lb,len(WQ),len(SQ)+len(KQ)-n0))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
