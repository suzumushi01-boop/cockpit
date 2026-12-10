import os,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-10 総司令「アプリ起動してたら、バックでも、画面オフでも移動履歴を残して」：iPhone 側でためた裏の点を、表に戻ったら走行履歴と OneDrive の記録に入れる
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({odLog:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    r=await pg.evaluate("""(()=>{const q=__qa,t0=Date.now()-3600e3,P=[];
      for(let i=0;i<20;i++)P.push({t:t0+i*30e3,la:35.70+i*0.001,lo:139.98,spd:40,hdg:0,alt:10,acc:8});   // 30秒ごと・約110mずつ進む
      P.push({t:t0+21*30e3,la:35.72,lo:139.98,spd:40,hdg:0,alt:10,acc:90});   // 精度が悪い点は落とす
      P.push({t:t0+22*30e3,la:35.7191,lo:139.98,spd:2,hdg:0,alt:10,acc:8});   // 止まっている間のぶれは落とす
      const before=q.trips().length,n=q.bgIngest(P),T=q.trips(),bg=T.filter(t=>t.bg);
      const saved=JSON.parse(localStorage.getItem('cockpitnav-trips')).filter(t=>t.bg).length,lg=JSON.parse(localStorage.getItem('odLog')||'{}');
      const lgN=Object.values(lg).reduce((a,h)=>a+h.trk.length,0);
      return{n,bg:bg.length,pts:bg[0]&&bg[0].pts.length,dist:bg[0]&&Math.round(bg[0].dist),saved,lgN,empty:q.bgIngest([])}})()""")
    print(r)
    print('OK ingest' if r['n']==20 and r['bg']==1 and r['pts']==20 else 'NG ingest')
    print('OK dist' if 1900<r['dist']<2300 else 'NG dist')
    print('OK saved' if r['saved']==1 else 'NG saved')
    print('OK odLog' if r['lgN']>=10 else 'NG odLog')
    print('OK empty' if r['empty']==0 else 'NG empty')
    print('OK setting' if await pg.evaluate("document.getElementById('bg-rec').checked") else 'NG setting')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
