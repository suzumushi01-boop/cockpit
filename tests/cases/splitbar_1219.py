import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-19 総司令「真ん中のバーをスライドすると上下の地図の大きさが変わるように（横も）」「地図ごとに地図の種類のボタン🛰️」「お気に入りは💜」「方向板はオフのとき🌏、オンのときは方向板をタップでオフ」
async def run(p,vw,shot):
  b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
  pg=await (await b.new_context(viewport={'width':vw[0],'height':vw[1]})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  async def route(r):
    u=r.request.url
    if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
    if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
    return await r.abort()
  await pg.route('**/*',route);await pg.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i',1);localStorage.setItem('cockpitnav',JSON.stringify({layoutP:'2',layoutL:'2'}))}")
  await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(1200)
  E=pg.evaluate
  await E("document.getElementById('go')&&document.getElementById('go').click()");await pg.wait_for_timeout(900)
  port=vw[1]>vw[0];tag='P' if port else 'L'
  r0=await E("(()=>{const b=document.getElementById('splitbar').getBoundingClientRect(),n=document.getElementById('nd').getBoundingClientRect(),m=document.querySelector('.pfd').getBoundingClientRect();return {b:[b.left,b.top,b.width,b.height],n:[n.left,n.top,n.width,n.height],m:[m.left,m.top,m.width,m.height]}})()")
  bx=r0['b'][0]+r0['b'][2]/2;by=r0['b'][1]+r0['b'][3]/2
  if port:
    ok=abs(by-(r0['n'][1]+r0['n'][3]+r0['m'][1])/2)<8
    await pg.mouse.move(bx,by);await pg.mouse.down();await pg.mouse.move(bx,by-150,steps=6);await pg.mouse.up();await pg.wait_for_timeout(900)
    r1=await E("(()=>{const n=document.getElementById('nd').getBoundingClientRect();return [n.height,JSON.parse(localStorage.getItem('cockpitnav')).splitP]})()")
    print(('OK drag'+tag) if ok and r1[0]<r0['n'][3]-100 and r1[1] and r1[1]<0.6 else 'NG drag%s %s %s'%(tag,r0,r1))
  else:
    ok=abs(bx-(r0['m'][0]+r0['m'][2]+r0['n'][0])/2)<8
    await pg.mouse.move(bx,by);await pg.mouse.down();await pg.mouse.move(bx+150,by,steps=6);await pg.mouse.up();await pg.wait_for_timeout(900)
    r1=await E("(()=>{const m=document.querySelector('.pfd').getBoundingClientRect();return [m.width,JSON.parse(localStorage.getItem('cockpitnav')).splitL]})()")
    print(('OK drag'+tag) if ok and r1[0]>r0['m'][2]+100 and r1[1] else 'NG drag%s %s %s'%(tag,r0,r1))
  await pg.screenshot(path=shot)
  if port:
    fv=await E("document.getElementById('favq').textContent")
    s=await E("(()=>{const a=__qa.viewCfg('big').base,b=__qa.viewCfg('mini').base;document.getElementById('b-satm').click();const q=[...document.querySelectorAll('#bpal [data-bpn]:not(.on)')];q[0].click();return [a,b,__qa.viewCfg('big').base,__qa.viewCfg('mini').base]})()")
    print('OK satMini' if fv=='🈁' and s[0]==s[2] and s[1]!=s[3] else 'NG satMini %s %s'%(fv,s))
    s=await E("(()=>{const a=__qa.viewCfg('big').base;document.getElementById('b-sat').click();const n=document.querySelectorAll('#bpal [data-bpn]').length;[...document.querySelectorAll('#bpal [data-bpn]:not(.on)')][1].click();return [a,__qa.viewCfg('big').base,n,!!document.getElementById('bpal')]})()")
    print('OK satBig' if s[0]!=s[1] and s[2]>=5 and not s[3] else 'NG satBig %s'%s)
    # 方向板：輪をタップ→隠れて🌏、🌏→戻る（中心のタップでは隠れない）
    c=await E("(()=>{const r=document.getElementById('mrose').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width/2,getComputedStyle(document.getElementById('b-earthm')).display]})()")
    await pg.mouse.click(c[0],c[1]);await pg.wait_for_timeout(300)
    k1=await E("document.body.classList.contains('noroseM')")
    await pg.mouse.click(c[0]+c[2]*0.85,c[1]);await pg.wait_for_timeout(300)
    k2=await E("[document.body.classList.contains('noroseM'),getComputedStyle(document.getElementById('b-earthm')).display]")
    await E("document.getElementById('b-earthm').click()");await pg.wait_for_timeout(200)
    k3=await E("[document.body.classList.contains('noroseM'),getComputedStyle(document.getElementById('b-earthm')).display]")
    print('OK roseTap' if c[3]=='none' and not k1 and k2==[True,'block'] and k3==[False,'none'] else 'NG roseTap %s %s %s %s'%(c,k1,k2,k3))
  print('ERR',errs[:2]);await b.close()
async def main():
  async with async_playwright() as p:
    await run(p,(402,874),'/tmp/sp_p.png');await run(p,(874,402),'/tmp/sp_l.png')
asyncio.run(main())
