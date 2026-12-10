import os,json,asyncio
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-10 総司令：総武線各駅停車（中野行き）で「しおさい・総武快速線［東京→千葉］」「次 京成船橋」と出た
# ・並んで走る線は候補にして ⇄ で切り替え（選んだ線を覚える）・「しおさい」など列車名より線名・路線名の向き（A→B）は出さない・次の駅は同じ会社の駅だけ
def way(i,pts):return {'type':'way','id':i,'geometry':[{'lat':a,'lon':b} for a,b in pts]}
OV={'elements':[
 {'type':'relation','id':1,'tags':{'name':'JR総武線（快速） (東京→千葉)','operator':'東日本旅客鉄道'}},
 {'type':'relation','id':2,'tags':{'name':'しおさい','operator':'東日本旅客鉄道'}},
 {'type':'relation','id':3,'tags':{'name':'JR中央・総武緩行線 (千葉→三鷹)','operator':'東日本旅客鉄道'}},
 {'type':'relation','id':4,'tags':{'name':'京成本線','operator':'京成電鉄'}},
 {'type':'node','id':91,'lat':35.7000,'lon':139.985,'tags':{'name':'東船橋','operator':'東日本旅客鉄道'}},
 {'type':'node','id':92,'lat':35.7010,'lon':139.966,'tags':{'name':'京成船橋','operator':'京成電鉄'}},
 {'type':'node','id':93,'lat':35.7001,'lon':139.955,'tags':{'name':'船橋','operator':'東日本旅客鉄道'}},
 way(11,[(35.70000,139.995),(35.70000,139.940)]),
 way(12,[(35.70015,139.995),(35.70015,139.940)]),
 way(13,[(35.7020,139.995),(35.7020,139.940)]),
 {'type':'way','id':11},{'type':'relation','id':1},{'type':'relation','id':2},
 {'type':'way','id':12},{'type':'relation','id':3},
 {'type':'way','id':13},{'type':'relation','id':4}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context()).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'overpass-api.de' in u and 'railway' in u:return await r.fulfill(body=json.dumps(OV),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route)
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    G=lambda la,lo:"(()=>{__qa.gpsOk({timestamp:Date.now(),coords:{latitude:%s,longitude:%s,accuracy:5,altitude:10,speed:16.7,heading:270}});__qa.setSt({trk:270,hdg:270,spd:60})})()"%(la,lo)
    S=G(35.70004,139.975)   # 快速の線路のほうが少し近い
    await pg.evaluate(S);await pg.evaluate("document.getElementById('b-train').click()");await pg.wait_for_timeout(2500)
    await pg.evaluate(S);await pg.wait_for_timeout(3000)
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK noTrainName' if 'しおさい' not in t else 'NG noTrainName %s'%t)
    print('OK noDir' if '→' not in t.split('次')[0] else 'NG noDir %s'%t)
    print('OK sw' if await pg.evaluate("!!document.querySelector('#trn [data-rlsw]')") else 'NG sw %s'%t)
    print('OK sameOp' if '京成船橋' not in t and '船橋' in t else 'NG sameOp %s'%t)
    await pg.evaluate(S);await pg.evaluate("document.querySelector('#trn [data-rlsw]').click()");await pg.wait_for_timeout(1200)
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK picked' if '緩行' in t and '快速' not in t.split('⇄')[0] else 'NG picked %s'%t)
    # GPSが快速側に寄っても、選んだ線のまま
    await pg.evaluate(G(35.69998,139.972));await pg.wait_for_timeout(2500)
    t=await pg.evaluate("document.getElementById('trn').textContent")
    print('OK sticky' if '緩行' in t.split('⇄')[0] else 'NG sticky %s'%t)
    print('OK saved' if await pg.evaluate("!!JSON.parse(localStorage.getItem('cockpitnav')).trPick") else 'NG saved')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
