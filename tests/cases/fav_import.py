import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-12 総司令「行き先リストを他のアプリの一覧から移植したい」：1行1か所（名前＋住所）を貼り付けて、お気に入りに取り込む
GSI={'千葉県船橋市浜町2-3-30':[139.99,35.68],'千葉県船橋市習志野4-12-40':[140.03,35.70]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'AddressSearch' in u:
        from urllib.parse import unquote
        q=unquote(u.split('q=')[1]);c=GSI.get(q)
        return await r.fulfill(body=json.dumps([{'geometry':{'coordinates':c}}] if c else []),content_type='application/json')
      if 'nominatim' in u:
        from urllib.parse import unquote
        u=unquote(u)
        return await r.fulfill(body=json.dumps([{'lat':'35.71','lon':'140.05'}] if 'コストコ' in u else []),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    E=pg.evaluate
    r=await E("[__qa.fiParse('IKEA Tokyo-Bay(イケア トウキョウベイ)　千葉県船橋市浜町2-3-30'),__qa.fiParse('★ 1.9km カインズ 船橋習志野店 千葉県船橋市習志野4-12-40'),__qa.fiParse('コストコ 千葉ニュータウン倉庫店')]")
    print('OK parse' if r[0]=={'name':'IKEA Tokyo-Bay(イケア トウキョウベイ)','addr':'千葉県船橋市浜町2-3-30'} and r[1]['name']=='カインズ 船橋習志野店' and r[2]=={'name':'コストコ 千葉ニュータウン倉庫店','addr':''} else 'NG parse %s'%r)
    await E("document.getElementById('fi-open').click()")
    await E("document.getElementById('fi-txt').value='IKEA Tokyo-Bay　千葉県船橋市浜町2-3-30\\nカインズ 船橋習志野店　千葉県船橋市習志野4-12-40\\nコストコ 千葉ニュータウン倉庫店\\nなぞの店　千葉県どこか1-1'")
    cat=await E("document.getElementById('fi-cat').value");await E("document.getElementById('fi-go').click()");await pg.wait_for_timeout(5000)
    f=await E("__qa.favs().map(x=>[x.name,x.cat])");left=await E("document.getElementById('fi-txt').value")
    print('OK added' if len(f)==3 and all(c==int(cat) for _,c in f) else 'NG added %s'%f)
    print('OK cat' if cat=='3' else 'NG cat %s'%cat)
    print('OK left' if left=='なぞの店　千葉県どこか1-1' else 'NG left %s'%left)
    await E("document.getElementById('fi-txt').value='IKEA Tokyo-Bay　千葉県船橋市浜町2-3-30'");await E("document.getElementById('fi-go').click()");await pg.wait_for_timeout(1500)
    print('OK dup' if await E("__qa.favs().length")==3 else 'NG dup')
    print('OK saved' if len(await E("JSON.parse(localStorage.getItem('cockpitnav-favs'))"))==3 else 'NG saved')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
