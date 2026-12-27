import os,asyncio
# 2026-12-27 総司令「今は距離順。あいうえお順にも」（かなは50音順、漢字で始まる名前は読みが分からないので後ろ）「２番目の画面へのアクセスがわかりにくい」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("""(()=>{const F=__qa.favsQ();F.length=0;[['ラーメン 津田沼',35.69,140.02],['永楽',35.701,139.981],['エコ・ピア薬円台店',35.72,140.05],['あおば食堂',35.75,140.10]].forEach((x,i)=>F.push({id:'q'+i,name:x[0],lat:x[1],lon:x[2],cat:5}));__qa.favOpen()})()""")
    nm="[...document.querySelectorAll('#f-list .trip .t')].map(x=>x.textContent.replace(/^●\\s*/,'').replace(/[☆]/g,'').trim())"
    d=await E(nm)
    await E("document.querySelector('#f-sort [data-fsort=a]').click()");a=await E(nm);on=await E("document.querySelector('#f-sort .on').textContent");sv=await E("__qa.pref().favSort")
    print('OK sortDist' if d and d[0].endswith('永楽') else 'NG sortDist %s'%d)
    print('OK sortAiueo' if [x.split()[-1] if False else x for x in a]==[x for x in a] and [y[-len(z):]==z for y,z in zip(a,['あおば食堂','エコ・ピア薬円台店','ラーメン 津田沼','永楽'])]==[True]*4 and on=='あいうえお順' and sv=='a' else 'NG sortAiueo %s %s %s'%(a,on,sv))
    t=await E("""(()=>{const d=document.getElementById('f-tools'),c=document.getElementById('f-chips');return{ok:!!d&&!!d.querySelector('#f-here')&&!!d.querySelector('#fi-box')&&!!(d.compareDocumentPosition(c)&Node.DOCUMENT_POSITION_FOLLOWING),open:d&&d.open}})()""")
    await E("const d=document.getElementById('f-tools');d.open=true;document.getElementById('fi-open').click()");vis=await E("!document.getElementById('fi-box').hidden&&document.getElementById('fi-box').offsetParent!==null")
    print('OK toolsTop' if t['ok'] and vis else 'NG toolsTop %s %s'%(t,vis))
    # 12/27：よみ（漢字の名前もよみで並ぶ）と★〜★★★
    await E("(()=>{const f=__qa.favsQ().find(x=>x.name==='永楽');document.querySelector('[data-fed=\"'+f.id+'\"]').click();document.querySelector('[data-fyomi]').value='エイラク';document.querySelector('[data-fsave=\"'+f.id+'\"]').click()})()")
    a2=await E(nm);y=await E("__qa.favsQ().find(x=>x.name==='永楽').yomi")
    print('OK yomiSort' if [n.split(' ')[0] for n in a2][:3]==['あおば食堂','永楽','エコ・ピア薬円台店'] and y=='えいらく' else 'NG yomiSort %s %s'%(a2,y))
    await E("(()=>{const f=__qa.favsQ().find(x=>x.name==='ラーメン 津田沼');const q=()=>document.querySelector('[data-fstar=\"'+f.id+'\"]');q().click();q().click();q().click()})()")
    await E("(()=>{const f=__qa.favsQ().find(x=>x.name==='エコ・ピア薬円台店');document.querySelector('[data-fstar=\"'+f.id+'\"]').click()})()")
    await E("document.querySelector('#f-sort [data-fsort=s]').click()");s3=await E(nm);st=await E("__qa.favsQ().map(x=>x.star||0)")
    print('OK starSort' if s3[0].startswith('ラーメン 津田沼') and '★★★' in s3[0] and s3[1].startswith('エコ・ピア薬円台店') and sorted(st)==[0,0,1,3] else 'NG starSort %s %s'%(s3,st))
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
