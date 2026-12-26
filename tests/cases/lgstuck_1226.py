import os,asyncio,json,urllib.parse,datetime
D=(datetime.datetime.utcnow()+datetime.timedelta(hours=9)-datetime.timedelta(days=2)).strftime('%Y-%m-%d')   # 12/27：日付を固定すると7日で消える処理に当たって落ちたので、2日前にする
P=D.replace('-','/')
# 2026-12-26 総司令「なにやらアラートが出た（iPad・未送信件数）」：送れない1時間で全部が止まらないように・理由を出す
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    puts=[]
    async def route(r):
      u=urllib.parse.unquote(r.request.url)
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'graph.microsoft.com' in u and r.request.method=='PUT':
        puts.append(u);bad=('/log/'+P+'/05-') in u
        return await r.fulfill(status=400 if bad else 200,body='{}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      if 'graph.microsoft.com' in u:return await r.fulfill(status=404,body='{}',content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("window.__odTest({tk:async()=>'tok',acct:{username:'qa'}})")
    await E("(()=>{const B=__qa.lgB();for(const k in B)delete B[k];B['2026-12-20/05']={trk:[[1,35.7,139.98,0,0]],wx:[],dirty:true};B['2026-12-20/06']={trk:[[2,35.7,139.98,0,0]],wx:[],dirty:true}})()".replace('2026-12-20',D))
    for i in range(3):await E("__qa.lgUp0()")
    r=await E("(()=>{const B=__qa.lgB();return{a:B['2026-12-20/05']&&[B['2026-12-20/05'].dirty,B['2026-12-20/05'].bad],b:!!B['2026-12-20/06']&&B['2026-12-20/06'].dirty,e:__qa.lgErr()}})()".replace('2026-12-20',D))
    sent6=any(('/log/'+P+'/06-') in x for x in puts)
    print('OK skipBad' if r['a']==[False,400] and sent6 and not r['b'] else 'NG skipBad %s %s'%(r,sent6))
    await E("(()=>{const B=__qa.lgB();B['2026-12-20/05']={trk:[[1,35.7,139.98,0,0]],wx:[],dirty:true}})()".replace('2026-12-20',D));await E("__qa.lgUp0()".replace('2026-12-20',D))
    q=await E("(async()=>{const R=await __qa.qaCheck();const x=(R.items||R||[]).find?((R.items||R).find(i=>i.id==='unsent'||i[0]==='unsent')):null;return JSON.stringify(x||R).slice(0,600)})()")
    print('OK whyShown' if '断られています（400' in q else 'NG whyShown %s'%q)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
