#!/usr/bin/env python3
"""本番用の成果物（または公開ページ）を実際に開いて、SYSTEM START まで起動できるか確かめる。
使い方：python3 scripts/smoke_site.py <URL>
環境変数 SMOKE_LEAFLET（leaflet.js の場所）と SMOKE_CHROME があれば、外へ通信せずに試す（自動検査 t44 用）"""
import asyncio, os, sys
from playwright.async_api import async_playwright
async def main(u):
    async with async_playwright() as p:
        kw = {'args': ['--no-sandbox']}
        if os.environ.get('SMOKE_CHROME'): kw['executable_path'] = os.environ['SMOKE_CHROME']
        b = await p.chromium.launch(**kw); pg = await b.new_page(viewport={'width': 1280, 'height': 800}); E = []
        pg.on('pageerror', lambda e: E.append(str(e)))
        lf = os.environ.get('SMOKE_LEAFLET')
        if lf:
            async def route(r):
                x = r.request.url
                if x.startswith(u): return await r.continue_()
                if 'leaflet.js' in x: return await r.fulfill(path=lf, content_type='application/javascript')
                return await r.abort()
            await pg.route('**/*', route)
        # OneDrive の自動サインインで Microsoft のログイン画面へ移ると開始ボタンが見えない（2026-11-30 配備停止の原因）。試験の間だけ「さっき試した」ことにして移らせない
        await pg.add_init_script("try{localStorage.setItem('odTry',String(Date.now()))}catch(e){}")
        await pg.goto(u, wait_until='domcontentloaded'); await pg.wait_for_timeout(3000)
        # 押す操作は画面の中で直接呼ぶ（第050号：本番の文字の形で開始画面が画面外にはみ出し、マウスで押せずに止まった）
        st = await pg.evaluate("(()=>{const g=document.getElementById('go'),s=document.getElementById('start');if(!g)return 'なし';const r=g.getBoundingClientRect();return `開始ボタン ${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.width)}×${Math.round(r.height)}・開始画面 ${s&&!s.hidden?'表示':'非表示'}・画面 ${innerWidth}×${innerHeight}`})()")
        print(st)
        if st == 'なし':
            d = os.environ.get('SMOKE_OUT', '/tmp/smoke-out'); os.makedirs(d, exist_ok=True)
            await pg.screenshot(path=d + '/smoke-nogo.png'); open(d + '/smoke-nogo.html', 'w', encoding='utf-8').write(await pg.content())
            print('開いたページ', pg.url, '・題名', await pg.title(), '・本文', (await pg.evaluate("document.body?document.body.innerText.slice(0,200):'(本文なし)'")).replace('\n', ' '), '・エラー', E[:3])
            await b.close(); sys.exit('起動試験：開始ボタンがない（画面の写真とHTMLを ' + d + ' に保存）')
        await pg.evaluate("document.getElementById('go').click()"); await pg.wait_for_timeout(4000)
        r = await pg.evaluate("({ok:!!document.getElementById('ck')&&document.getElementById('start').hidden,qa:typeof window.__qa!=='undefined'||typeof window.__odTest!=='undefined',build:(document.documentElement.innerHTML.match(/const BUILD='(\\d+)'/)||[])[1]})")
        await pg.goto(u + ('&' if '?' in u else '?') + 'qa=1', wait_until='domcontentloaded'); await pg.wait_for_timeout(2000)
        qa1 = await pg.evaluate("typeof window.__qa!=='undefined'||typeof window.__odTest!=='undefined'")
        await b.close()
        bad = [e for e in E if any(k in e for k in ('SyntaxError', 'ReferenceError', 'is not defined', 'is not a function'))]
        print('起動', r['ok'], '・BUILD', r['build'], '・検査用の窓口', r['qa'] or qa1, '・エラー', E[:3])
        if bad or not r['ok'] or r['qa'] or qa1: sys.exit('起動試験：失敗')
        print('起動試験：合格')
asyncio.run(main(sys.argv[1]))
