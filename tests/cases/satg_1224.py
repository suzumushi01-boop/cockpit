import os,asyncio,json
# 2026-12-24 総司令「Google の航空写真の方が見やすい。限界に挑戦して」：写真くっきり（写真を少し暗く・道は半透明の線・文字は白に黒ふち・z20まで）
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fixtures','liberty_layers.json')
LIB=[l for l in json.load(open(FX))['layers'] if l['type']!='raster']
for l in LIB:
  if l['type']!='background':l['source']='openmaptiles'
STY={'version':8,'sources':{'openmaptiles':{'type':'vector','tiles':['https://tiles.test/{z}/{x}/{y}.pbf'],'maxzoom':14}},'layers':LIB}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox','--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    pg=await (await b.new_context(viewport={'width':402,'height':874})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'maplibre-gl.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/maplibre-gl/dist/maplibre-gl.js',content_type='application/javascript')
      if 'styles/liberty' in u:return await r.fulfill(body=json.dumps(STY),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if u.startswith('https://tiles.test/') or 'seamlessphoto' in u:return await r.fulfill(status=204,body='',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    pref={'base':'標準','baseOn':['標準','航空写真'],'v':{'big':{'base':'写真くっきり','z':16,'cm':'昼','wx':{},'hz':{}}}}
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',%s);sessionStorage.setItem('i',1)}"%json.dumps(json.dumps(pref)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(2500)
    on=await E("JSON.parse(localStorage.getItem('cockpitnav')).baseOn")
    print('OK candidate' if on and '写真くっきり' in on and '標準' in on else 'NG candidate %s'%on)
    S="(()=>{const m=__qa.bigVm();if(!m)return null;const s=m.getStyle();const g=id=>s.layers.find(l=>l.id===id);return {first:s.layers[1]&&s.layers[1].id,ph:g('g_photo')&&g('g_photo').paint,src:s.sources.photo&&s.sources.photo.tiles[0],ids:s.layers.map(l=>l.id).filter(i=>/^g_/.test(i)),sym:s.layers.filter(l=>l.type==='symbol').map(l=>l.paint&&l.paint['text-halo-color']),pri:g('g_rd_r')&&JSON.stringify(g('g_rd_r').paint)}})()"
    a=await E(S)
    ok=a and a['first']=='g_photo' and 'seamlessphoto' in a['src'] and abs(a['ph']['raster-brightness-max']-0.8)<0.01 and all(i in a['ids'] for i in ['g_rd_h','g_rd_r','g_rd_m','g_rc_r','g_rl','g_rl2']) and a['sym'] and all('rgba(0,0,0' in (x or '') for x in a['sym']) and '0.7' in a['pri']
    print('OK style' if ok else 'NG style %s'%a)
    mz=await E("__qa.bigM().getMaxZoom()");print('OK zoom20' if mz==20 else 'NG zoom20 %s'%mz)
    await E("(()=>{const i=document.getElementById('sg-ph');i.value=60;i.dispatchEvent(new Event('input',{bubbles:true}));const r=document.getElementById('sg-rd');r.value=40;r.dispatchEvent(new Event('input',{bubbles:true}))})()");await pg.wait_for_timeout(1800)
    c=await E(S)
    print('OK slider' if c and abs(c['ph']['raster-brightness-max']-0.6)<0.01 and '0.4' in c['pri'] else 'NG slider %s'%(c and (c['ph'],c['pri'][:120])))
    # 2026-12-25 写真の上の道を出す・消す（文字は残す）
    await E("document.getElementById('b-phrd').click()");await pg.wait_for_timeout(1800)
    o=await E("(()=>{const s=__qa.bigVm().getStyle();return [s.layers.some(l=>/^g_r[dc]_|^g_rl/.test(l.id)),s.layers.some(l=>l.type==='symbol'),s.layers[1]&&s.layers[1].id,document.getElementById('b-phrd').textContent]})()")
    await E("document.getElementById('b-phrd').click()");await pg.wait_for_timeout(1800)
    o2=await E("(()=>{const s=__qa.bigVm().getStyle();return s.layers.some(l=>/^g_rd_/.test(l.id))})()")
    print('OK roadToggle' if o[0]==False and o[1] and o[2]=='g_photo' and o[3].endswith('OFF') and o2 else 'NG roadToggle %s %s'%(o,o2))
    # ほかの地図に替えると、また z18 まで
    await E("__qa.bigM().setZoom(20,{animate:false})");await E("(()=>{const v=__qa.VS?__qa.VS.find(x=>x.id==='big'):null;})()")
    await E("(()=>{const P=__qa.pref();P.v.big.base='標準';})()")
    try:await E("__qa.applyAll&&__qa.applyAll()")
    except Exception:pass
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
