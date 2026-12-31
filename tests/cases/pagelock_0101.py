import os,asyncio
# 2027-01-01 総司令「アイコンを移動させようとすると、地図全体が動く」：移動モードのアイコンは最初の少しの動きでも止める・ボタンは12pxまで止めない・ページがずれたら戻す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    js="""([sel,dx,ed])=>{const el=document.querySelector(sel);if(!el)return 'none';document.body.classList.toggle('mvedit',ed);const r=el.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;const T=(X)=>new Touch({identifier:1,target:el,clientX:X,clientY:y});el.dispatchEvent(new TouchEvent('touchstart',{touches:[T(x)],bubbles:true,cancelable:true}));const m=new TouchEvent('touchmove',{touches:[T(x+dx)],bubbles:true,cancelable:true});el.dispatchEvent(m);el.dispatchEvent(new TouchEvent('touchend',{touches:[],changedTouches:[T(x+dx)],bubbles:true,cancelable:true}));document.body.classList.remove('mvedit');return m.defaultPrevented}"""
    a=await E(js,['.mvok',4,True]);c=await E(js,['#go',4,False]);d=await E(js,['#go',20,False])
    print('OK mvStop' if a is True else 'NG mvStop %s'%a)
    print('OK btnTap' if c is False and d is True else 'NG btnTap %s %s'%(c,d))
    r=await E("(()=>{document.documentElement.style.overflow='auto';document.body.style.width='3000px';scrollTo(80,0);return new Promise(f=>setTimeout(()=>{const v=scrollX;document.documentElement.style.overflow='';document.body.style.width='';f(v)},200))})()")
    print('OK unscroll' if r==0 else 'NG unscroll %s'%r)
    g=await E("(()=>{const el=document.querySelector('.mvok');const e=new Event('dragstart',{bubbles:true,cancelable:true});el.dispatchEvent(e);const c=new Event('contextmenu',{bubbles:true,cancelable:true});el.dispatchEvent(c);return[e.defaultPrevented,c.defaultPrevented,getComputedStyle(el).webkitUserSelect||getComputedStyle(el).userSelect]})()")
    print('OK noDrag' if g[0] and g[1] and g[2]=='none' else 'NG noDrag %s'%g)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
