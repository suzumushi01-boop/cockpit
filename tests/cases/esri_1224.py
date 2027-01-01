# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
# 無料枠の月は太平洋時間（アプリの ptMonth と同じ。日本の1日の夕方まではまだ前の月）
import os,asyncio,json
# 2026-12-24 総司令「Esri をやる。Google のも試したい。無料枠内しか見れないようにして、いざという時は切り替えたい」
from playwright.async_api import async_playwright
import base64
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fixtures','liberty_layers.json')
LIB=[l for l in json.load(open(FX))['layers'] if l['type']!='raster']
for l in LIB:
  if l['type']!='background':l['source']='openmaptiles'
STY={'version':8,'sources':{'openmaptiles':{'type':'vector','tiles':['https://tiles.test/{z}/{x}/{y}.pbf'],'maxzoom':14}},'layers':LIB}
S={'mode':'ok','et':0,'used':0}
async def run(p,pref,mode,used=0):
    S['mode']=mode;S['et']=0;S['used']=used
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox','--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if 'styles/liberty' in u:return await r.fulfill(body=json.dumps(STY),content_type='application/json',headers=h)
      if '/etile/' in u:
        S['et']+=1
        if S['mode']=='limit':return await r.fulfill(status=429,body='{"error":"limit"}',content_type='application/json',headers=h)
        return await r.fulfill(body=PNG,content_type='image/png',headers=h)
      if '/gquota' in u:
        A={k:{'used':0,'limit':v,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')} for k,v in {'gplace':1000,'gtile':100000,'etile':2000000}.items()};A['etile']['used']=S['used']
        import time;mo=__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m');[A[k].update(month=mo) for k in A]
        return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
      if u.startswith('https://tiles.test/') or 'seamlessphoto' in u:return await r.fulfill(status=204,body='',headers=h)
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',%s);sessionStorage.setItem('i',1)}"%json.dumps(json.dumps(pref)))
    await pg.add_init_script("window.__ml=[];document.addEventListener('DOMContentLoaded',()=>{const e=document.getElementById('msg');if(e)new MutationObserver(()=>__ml.push(e.textContent)).observe(e,{childList:true,characterData:true,subtree:true})})")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(3000)
    return b,pg,E,errs
async def main():
  async with async_playwright() as p:
    pref={'eTiles':True,'gTiles':True,'v':{'big':{'base':'写真くっきり（Esri）','z':16,'cm':'昼','wx':{},'hz':{}}}}
    b,pg,E,errs=await run(p,pref,'ok')
    names=await E("__qa.BASEDEF?__qa.BASEDEF.map(x=>x.n):[...document.querySelectorAll('#bsel input,#bsel label')].map(e=>e.textContent)")
    st=await E("(()=>{const m=__qa.bigVm();if(!m)return null;const s=m.getStyle();return {t:s.sources.photo&&s.sources.photo.tiles[0],mz:s.sources.photo&&s.sources.photo.maxzoom,first:s.layers[1]&&s.layers[1].id}})()")
    base=await E("__qa.pref().v.big.base");mz=await E("__qa.bigM().getMaxZoom()")
    print('OK esriStyle' if st and '/etile/' in st['t'] and st['mz']==19 and st['first']=='g_photo' and base=='写真くっきり（Esri）' and mz==20 and S['et']>0 else 'NG esriStyle %s %s %s %s'%(st,base,mz,S['et']))
    att=await E("document.body.innerText.includes('Powered by Esri')")
    print('OK attribution' if att else 'NG attribution')
    q=await E("document.getElementById('et-on').checked")
    print('OK setting' if q else 'NG setting')
    await b.close()
    # 無料分を使い切った（中継が 429）→ 国土地理院の写真くっきりに切り替え
    b,pg,E,errs2=await run(p,pref,'limit');await pg.wait_for_timeout(1500)
    base=await E("__qa.pref().v.big.base");m=' '.join(await E("__ml"))
    print('OK fallLimit' if base=='写真くっきり' and '切り替え' in (m or '') else 'NG fallLimit %s %s'%(base,m))
    await b.close()
    # 使い切っているのが分かっていれば最初から出さない
    b,pg,E,errs3=await run(p,pref,'ok',used=2000000);await E("__qa.gqFetch&&__qa.gqFetch()");await pg.wait_for_timeout(500)
    await E("(()=>{const P=__qa.pref();P.v.big.base='写真くっきり（Esri）';})()")
    try:await E("__qa.applyAllViews&&__qa.applyAllViews()")
    except Exception:pass
    await b.close()
    print('ERR',(errs+errs2+errs3)[:2])
asyncio.run(main())
