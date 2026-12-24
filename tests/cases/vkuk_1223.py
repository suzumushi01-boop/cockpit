import os,asyncio,json
# 2026-12-23 総司令「このアプリ（navico）は地図が見やすいと定評がある」→「お願いにゃ。道路の色もカスタマイズ可能に」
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
      if u.startswith('https://tiles.test/'):return await r.fulfill(status=204,body='',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    # 地図の候補を絞っている端末（くっきりを知らない）
    pref={'base':'くっきり','baseOn':['標準','おだやか','航空写真'],'v':{'big':{'base':'くっきり','z':16,'cm':'昼','wx':{},'hz':{}}}}
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',%s);sessionStorage.setItem('i',1)}"%json.dumps(json.dumps(pref)))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1000)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(2500)
    on=await E("JSON.parse(localStorage.getItem('cockpitnav')).baseOn")
    print('OK candidate' if on and on[0]=='くっきり' and '標準' in on and '写真くっきり' in on and len(on)==5 else 'NG candidate %s'%on)
    S="(()=>{const m=__qa.bigVm();if(!m)return null;const s=m.getStyle();const g=id=>s.layers.find(l=>l.id===id);return {n:s.layers.length,ids:s.layers.map(l=>l.id).filter(i=>/^k_/.test(i)),bg:g('k_bg')&&g('k_bg').paint['background-color'],top:g('k_rd_top')&&JSON.stringify(g('k_rd_top').paint['line-color']),sym:s.layers.filter(l=>l.type==='symbol').length}})()"
    a=await E(S)
    ok=a and all(i in a['ids'] for i in ['k_bg','k_rd_top','k_rd_mn','k_rd_svc','k_bld','k_bls','k_rv','k_sea','k_fm','k_wd','k_gr','k_shp','k_rl','k_sw']) and a['sym']>0 and '#3fa66a' in a['top'] and '#f2a541' in a['top']
    print('OK style' if ok else 'NG style %s'%a)
    # 設定：色の一覧（31色）があり、変えるとすぐ描き直す。元に戻せる
    n=await E("document.querySelectorAll('#vk-col input[type=color]').length")
    await E("(()=>{const i=document.querySelector('#vk-col [data-vk=hw]');i.value='#ff00aa';i.dispatchEvent(new Event('input',{bubbles:true}))})()");await pg.wait_for_timeout(1800)
    c=await E(S)
    print('OK colorLive' if n==31 and c and '#ff00aa' in c['top'] and await E("__qa.vkc('hw')")=='#ff00aa' else 'NG colorLive %s %s'%(n,c and c['top'][:80]))
    await E("document.getElementById('vk-rst').click()");await pg.wait_for_timeout(1800)
    d=await E(S)
    print('OK reset' if d and '#3fa66a' in d['top'] and not (await E("JSON.parse(localStorage.getItem('cockpitnav')).vcol||null")) else 'NG reset')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
