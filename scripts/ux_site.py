#!/usr/bin/env python3
"""画面操作性の検査（第052号）：SYSTEM START を、人が触るのと同じ方法（画面の座標を押す）で押せるか。
起動処理の検査（smoke_site.py：ページの中で直接押す）とは分けている。
・画面の大きさ：874×402・812×375（横向きのスマホ）、375×812（縦向き）、1280×800
・文字：ウェブフォントが届いた場合と届かない場合の両方（--fonts real|block|wide）
  real＝本物を取りに行く（配備前）、block＝届かない、wide＝届いた場合の代わりに幅の広い文字で試す（外へ通信しない自動検査用）
・ボタンが画面の外なら、開始画面をスクロールして画面に入れてから押す。押せなかったら画面の写真と位置を保存して失敗にする
使い方：python3 scripts/ux_site.py <URL> <保存先> [--fonts real,block] [--browser chromium,webkit]
環境変数 SMOKE_LEAFLET・SMOKE_CHROME があれば外へ通信しない（自動検査 t46 用）"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
SIZES = [(874, 402), (812, 375), (375, 812), (1280, 800)]
WIDE = "@font-face{font-family:'B612';src:local('DejaVu Sans Bold'),local('DejaVu Sans'),local('Liberation Sans');}@font-face{font-family:'B612 Mono';src:local('DejaVu Sans Mono')}"
def arg(name, dflt):
    return sys.argv[sys.argv.index(name) + 1].split(',') if name in sys.argv else dflt
async def one(p, bname, u, out, w, h, fonts):
    kw = {}
    if bname == 'chromium':
        kw['args'] = ['--no-sandbox']
        if os.environ.get('SMOKE_CHROME'): kw['executable_path'] = os.environ['SMOKE_CHROME']
    b = await getattr(p, bname).launch(**kw)
    ctx = await b.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=w < 900)
    pg = await ctx.new_page(); E = []
    pg.on('pageerror', lambda e: E.append(str(e)))
    lf = os.environ.get('SMOKE_LEAFLET')
    async def route(r):
        x = r.request.url
        if 'fonts.googleapis.com' in x or 'fonts.gstatic.com' in x:
            if fonts == 'block': return await r.abort()
            if fonts == 'wide': return await r.fulfill(body=WIDE, content_type='text/css')
            return await r.continue_()
        if lf:
            if x.startswith(u): return await r.continue_()
            if 'leaflet.js' in x: return await r.fulfill(path=lf, content_type='application/javascript')
            return await r.abort()
        return await r.continue_()
    await pg.route('**/*', route)
    await pg.add_init_script("try{localStorage.setItem('odTry',String(Date.now()))}catch(e){}")   # 自動サインインでログイン画面へ移らせない
    await pg.goto(u, wait_until='domcontentloaded'); await pg.wait_for_timeout(2500)
    try: await pg.evaluate("document.fonts&&document.fonts.ready")
    except Exception: pass
    info = await pg.evaluate("""(()=>{const g=document.getElementById('go'),ov=document.getElementById('start');if(!g)return null;
      const before=g.getBoundingClientRect();g.scrollIntoView({block:'center'});const r=g.getBoundingClientRect(),cx=r.left+r.width/2,cy=r.top+r.height/2,top=document.elementFromPoint(cx,cy);
      return{before:[before.left,before.top,before.width,before.height].map(Math.round),rect:[r.left,r.top,r.width,r.height].map(Math.round),cx,cy,vw:innerWidth,vh:innerHeight,
        inView:r.top>=0&&r.left>=0&&r.bottom<=innerHeight&&r.right<=innerWidth,hit:!!top&&(top===g||g.contains(top)),scrolled:ov?ov.scrollTop:0,
        font:getComputedStyle(document.querySelector('.card h1')).fontFamily,b612:document.fonts?document.fonts.check("700 20px 'B612'"):null}})()""")
    ok = False
    if info and info['inView'] and info['hit']:
        if w < 900: await pg.touchscreen.tap(info['cx'], info['cy'])
        else: await pg.mouse.click(info['cx'], info['cy'])
        await pg.wait_for_timeout(2500)
        ok = await pg.evaluate("document.getElementById('start').hidden")
    tag = f'{bname}-{w}x{h}-{fonts}'
    res = {'case': tag, 'ok': bool(ok), 'info': info, 'errors': E[:3]}
    if not ok:
        os.makedirs(out, exist_ok=True)
        await pg.screenshot(path=f'{out}/{tag}.png')
        json.dump(res, open(f'{out}/{tag}.json', 'w'), ensure_ascii=False, indent=1)
    await b.close()
    print(('合格 ' if ok else '不合格 ') + tag, '・位置', info and info['before'], '→', info and info['rect'], '・スクロール', info and info['scrolled'], '・文字', info and info['b612'])
    return ok
async def main():
    u, out = sys.argv[1], sys.argv[2]
    fonts = arg('--fonts', ['block', 'wide']); brs = arg('--browser', ['chromium'])
    async with async_playwright() as p:
        allok = True
        for bname in brs:
            for (w, h) in SIZES:
                for f in fonts:
                    allok &= await one(p, bname, u, out, w, h, f)
    print('画面操作性：' + ('合格' if allok else '不合格（' + out + ' に画面の写真と位置）'))
    sys.exit(0 if allok else 1)
asyncio.run(main())
