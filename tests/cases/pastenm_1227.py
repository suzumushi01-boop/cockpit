import os,asyncio,json
# 2026-12-27 総司令「肝心の店の名前が入ってない」：「店名　住所」を並べて貼り付けたら、それぞれの店名で出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
TX="まなっちガレージ　千葉県千葉市花見川区柏井町1258-1\nマキタ　千葉県市川市原木3丁目18-14\n洗車場 アラウンジャー　千葉県船橋市高根町2659-1\n洗車場 大穴南　千葉県船橋市大穴南5丁目11-1\nジェームズ　千葉県千葉市美浜区幸町1丁目26-5"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'AddressSearch' in u:return await r.fulfill(body=json.dumps([{'geometry':{'coordinates':[140.05,35.70]},'properties':{'title':'x'}}]),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    P=await E("t=>__qa.diParse(t)",TX)
    want=['まなっちガレージ','マキタ','洗車場 アラウンジャー','洗車場 大穴南','ジェームズ']
    print('OK parseNames' if P['an']==want and len(P['addr'])==5 else 'NG parseNames %s'%P)
    o=await E("async t=>(await __qa.diFind(t)).map(x=>[x.name,x.addr])",TX)
    print('OK findNames' if [x[0] for x in o]==want and o[0][1].startswith('千葉県千葉市花見川区柏井町1258-1') else 'NG findNames %s'%o)
    one=await E("async t=>(await __qa.diFind(t)).map(x=>x.name)","千葉県船橋市大穴南5丁目11-1")
    print('OK addrOnly' if one==['千葉県船橋市大穴南5丁目11-1'] else 'NG addrOnly %s'%one)
    c=await E("(()=>{document.getElementById('d-ocr').hidden=false;document.getElementById('d-ocr-t').value='x';document.getElementById('d-ocr-clr').click();return[document.getElementById('d-ocr-t').value,document.getElementById('d-img-res').children.length,document.getElementById('d-img-st').textContent,document.getElementById('d-ocr').hidden]})()")
    print('OK clearBtn' if c==['',0,'',True] else 'NG clearBtn %s'%c)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
