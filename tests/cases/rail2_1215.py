import os,asyncio
# 2026-12-15 総司令「路線図を地上の鉄道・地下鉄で分けてオンオフ」「クルマの画面からも」「カメラで一番上のクルマが見えない」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
J={"elements":[{"type":"way","id":1,"tags":{"railway":"rail"},"geometry":[{"lat":35.68,"lon":139.76},{"lat":35.69,"lon":139.77}]},{"type":"way","id":2,"tags":{"railway":"subway"},"geometry":[{"lat":35.68,"lon":139.77},{"lat":35.69,"lon":139.76}]}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(400)
    n=await pg.evaluate("[...document.querySelectorAll('.pg[data-p=nav] button')].map(b=>b.textContent).join('|')")
    await pg.evaluate("const b=document.querySelector('.pg[data-p=map] [data-wx=rail]');if(!b.classList.contains('on'))b.click()")
    import json
    await pg.evaluate("j=>__qa.rlSetT(j)",J);a=await pg.evaluate("__qa.rlN()")
    await pg.evaluate("document.getElementById('b-rls').click()");c=await pg.evaluate("__qa.rlN()")
    await pg.evaluate("document.getElementById('b-rlr').click()");d=await pg.evaluate("__qa.rlN()")
    print('OK railKind' if '路線図' in n and '地下鉄' in n and a>c>d else 'NG railKind %s %s %s'%(a,c,d))
    b0=await pg.evaluate("Math.round(document.querySelector('#modeseg [data-mode=car]').getBoundingClientRect().top)")
    await pg.click('#modeseg [data-mode=car]');await pg.wait_for_timeout(200)
    r=await pg.evaluate("(()=>{const sg=document.getElementById('modepop').getBoundingClientRect(),c=document.querySelector('#modeseg [data-mode=car]').getBoundingClientRect(),hd=document.querySelector('.ann').getBoundingClientRect();return [Math.round(sg.top),Math.round(c.top),Math.round(hd.top)]})()")
    print('OK modeDrop' if abs(r[0]-b0)<=6 else 'NG modeDrop %s %s'%(r,b0))
    await pg.click('#modepop [data-mp=car]');await pg.set_viewport_size({'width':874,'height':402});await pg.wait_for_timeout(400)
    await pg.click('#modeseg [data-mode=car]');await pg.wait_for_timeout(200)
    v=await pg.evaluate("[...document.querySelectorAll('#modepop button')].map(b=>{const q=b.getBoundingClientRect(),e=document.elementFromPoint(q.x+q.width/2,q.y+q.height/2);return e&&b.contains(e)?1:0}).join('')")
    print('OK modeDropL' if v and set(v)=={'1'} and len(v)>=4 else 'NG modeDropL %s'%v)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
