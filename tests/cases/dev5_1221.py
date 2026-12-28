import os,asyncio,json
# 2026-12-21 総司令「iPad も使う。表示パターンに iPad と iPhone16Pro赤 も足して」＋②③の行で名前とボタンが重なっていた
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
SRC={'name':'iPhone16Pro','t':9e12,'p':{'acDR':150}}
async def run(p,vw):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport=vw)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  async def route(r):
    u=r.request.url
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    return await r.abort()
  await pg.route('**/*',route)
  await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify({acDR:46}));localStorage.setItem('cockpitnav-devs',JSON.stringify({ip16:%s,ip11k:%s}))}"%(json.dumps(SRC),json.dumps(SRC)))
  await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
  await pg.evaluate("document.getElementById('b-dev3').click()");await pg.wait_for_timeout(200)
  names=await pg.evaluate("[...document.querySelectorAll('[data-dpick]')].map(b=>b.textContent)")
  await pg.evaluate("document.querySelector('[data-dpick=ipad]').click()");await pg.wait_for_timeout(200)
  me=await pg.evaluate("(()=>{const P=JSON.parse(localStorage.getItem('cockpitnav'));return [P.devSlot,P.devName,document.querySelector('[data-dpick=ipad]').textContent]})()")
  # 重なり：各行の名前の欄と、ボタンが重ならない
  ov=await pg.evaluate("""(()=>{const bad=[];const I=(a,b)=>!(a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1);
    for(const r of document.querySelectorAll('#pat-dev .devr')){const s=r.querySelector('span').getBoundingClientRect(),bs=[...r.querySelectorAll('button')].map(x=>x.getBoundingClientRect());
      bs.forEach((x,i)=>{if(I(s,x))bad.push('name-btn'+i);bs.forEach((y,j)=>{if(j>i&&I(x,y))bad.push('btn'+i+'-'+j)})})}
    return [document.querySelectorAll('#pat-dev .devr').length,bad]})()""")
  await b.close();return names,me,ov,errs
async def main():
  async with async_playwright() as p:
    for vw in [{'width':390,'height':844},{'width':844,'height':390},{'width':1024,'height':768}]:
      names,me,ov,errs=await run(p,vw)
      ok=len(names)==17 and names[7].startswith('⑧ 空き') and names[5].startswith('⑥ Web版 iPhone16Pro') and names[6].startswith('⑦ Web版 iPhone11Pro') and names[3].startswith('④ iPad') and names[4].startswith('⑤ iPhone16Pro赤') and me[0]=='ipad' and me[1]=='iPad' and '（この端末）' in me[2]
      print(('OK five' if ok else 'NG five %s %s'%(names,me))+' %d'%vw['width'])
      print(('OK noOverlap' if ov[0]==6 and not ov[1] else 'NG noOverlap %s'%ov)+' %d'%vw['width'])
      print('ERR',errs[:3])
asyncio.run(main())
