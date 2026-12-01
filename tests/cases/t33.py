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
    # 以前の共通の値（渋滞だけ）を持つ端末
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({ttKey:'K',trLv:2}))")
    await pg.goto('https://app/');await pg.wait_for_timeout(800)
    g=lambda: pg.evaluate("[document.getElementById('tr-lv').value,document.getElementById('tr-lv-m').value,document.getElementById('b-trlv').textContent]")
    print('init',await g())
    # 小地図を「設定中」にしてボタン → 小地図だけ変わる
    await pg.evaluate("document.querySelector('.tgtb[data-v=mini]').click()");await pg.wait_for_timeout(200)
    await pg.evaluate("document.getElementById('b-trlv').click()");await pg.wait_for_timeout(300)
    a=await g();print('mini tap',a)
    print('OK miniOnly' if a[0]=='2' and a[1]=='3' and a[2]=='渋滞 オフ' else 'NG miniOnly')   # 2026-12-01：渋滞だけ → オフ（出さない）→ 全部 の順
    # 大地図に戻すとボタンは大地図の段階を表示
    await pg.evaluate("document.querySelector('.tgtb[data-v=big]').click()");await pg.wait_for_timeout(200)
    a=await g();print('OK bigLabel' if a[2]=='渋滞 渋滞だけ' else 'NG bigLabel',a)
    # 設定の選択で大地図だけ変える
    await pg.evaluate("(()=>{const e=document.getElementById('tr-lv');e.value='1';e.dispatchEvent(new Event('change'))})()");await pg.wait_for_timeout(300)
    j=await pg.evaluate("JSON.parse(localStorage.getItem('cockpitnav')).v")
    print('OK saved' if j['big'].get('trLv')==1 and j['mini'].get('trLv')==3 else 'NG saved',j['big'].get('trLv'),j['mini'].get('trLv'))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
