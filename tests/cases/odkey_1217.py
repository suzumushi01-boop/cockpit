import os,asyncio,json
# 2026-12-17 総司令「公共交通オープンデータのキーの欄が見つからない」「なんとも賑やか」：キーの画面を独立・電車の枠から開ける・設定の検索で見つかる
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'api.odpt.org' in u:return await r.fulfill(body='[]',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({train:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=pg.evaluate
    await J("document.getElementById('trn').click()");await pg.wait_for_timeout(300)
    has=await J("!!document.querySelector('#trn [data-odkey]')")
    await J("document.querySelector('#trn [data-odkey]').click()")
    vis=await J("!document.getElementById('sh-odkey').hidden")
    await J("document.getElementById('odk-in').value='TESTKEY1234';document.getElementById('odk-save').click()");await pg.wait_for_timeout(1500)
    k=await J("JSON.parse(localStorage.getItem('cockpitnav')).odKey")
    print('OK keyFromPanel' if has and vis and k=='TESTKEY1234' else 'NG keyFromPanel %s %s %s'%(has,vis,k))
    await J("document.getElementById('sh-odkey').hidden=true")
    nochip=await J("!document.querySelector('#trn [data-odkey]')")
    await J("document.getElementById('b-set')?document.getElementById('b-set').click():0");await pg.wait_for_timeout(300)
    await J("(i=>{i.value='オープンデータ';i.dispatchEvent(new Event('input',{bubbles:true}))})(document.getElementById('set-q'))");await pg.wait_for_timeout(300)
    f=await J("(b=>!!b&&!b.closest('.sblk[hidden]'))(document.getElementById('b-odkey2'))")
    print('OK keyInSettings' if nochip and f else 'NG keyInSettings %s %s'%(nochip,f))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
