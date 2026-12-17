import os,asyncio,json
# 2026-12-17 総司令「何駅から何駅へ・次の駅・あと何分」「どの電車に乗っているかスクショ（の文字）で伝えるから受け取って」「遅延情報も」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
T1="08:22\n発\n東船橋\nJB J R総武線\n千葉行 10両\n発 2 番線\n着 4 番線\n155円\n08:25着\n08:28発\n津田沼\nJO J R総武線快速\n逗子行 15両\nほぼ定刻\n通過 東船橋\n乗換不要 東京\nJ R横須賀線\n逗子行 15両\n到着済\n09:08 着 品川\n目的のお店や施設を追加"
T2="東船橋→品川\n2026年12月17日(木)\n08:22発→09:08着(46分)\n■東船橋\n｜　ＪＲ総武線(千葉行)\n◇津田沼\n｜　ＪＲ総武線快速(逗子行)\n■品川"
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
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify({train:true}))")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    a=await pg.evaluate("JSON.stringify(__qa.trParse(%s))"%json.dumps(T1,ensure_ascii=False))
    j=json.loads(a)
    print('OK parseShot' if [x['n'] for x in j['list']]==['東船橋','津田沼','品川'] and j['list'][1]['a']==505 and j['list'][1]['d']==508 and j['list'][2]['a']==548 and 'JR総武線快速 逗子行' in j['trains'] else 'NG parseShot %s'%a)
    j=json.loads(await pg.evaluate("JSON.stringify(__qa.trParse(%s))"%json.dumps(T2,ensure_ascii=False)))
    print('OK parseShare' if [x['n'] for x in j['list']]==['東船橋','津田沼','品川'] and j['list'][0]['d']==502 and j['list'][2]['a']==548 else 'NG parseShare %s'%j)
    ok=await pg.evaluate("__qa.trPaste(%s)"%json.dumps(T1,ensure_ascii=False));await pg.wait_for_timeout(300)
    r=await pg.evaluate("(o=>[o.from,o.via.map(v=>v.n).join(','),o.to].join('|'))(JSON.parse(localStorage.getItem('cockpitnav')).trRoute)")
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK pasteRoute' if ok and r=='東船橋|津田沼|品川' and '東船橋 → 品川' in t and '予定：津田沼 08:25着' in t and '品川 09:08着' in t else 'NG pasteRoute %s %s'%(r,t[:300]))
    await pg.evaluate("document.getElementById('b-trsel').click()")
    print('OK pasteBtn' if await pg.evaluate("!!document.querySelector('#trsel-list [data-tsel=paste]')") else 'NG pasteBtn')
    await pg.evaluate("window.dlData=null");await pg.evaluate("(()=>{const o=JSON.parse(localStorage.getItem('cockpitnav'));})()")
    await pg.evaluate("document.getElementById('sh-trsel').hidden=true;document.getElementById('trn').click()");await pg.wait_for_timeout(300)
    print('OK jrLink' if await pg.evaluate("!!document.querySelector('#trn a[href*=\"traininfo.jreast\"]')") else 'NG jrLink')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
