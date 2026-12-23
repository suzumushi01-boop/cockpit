import os,asyncio,json,datetime
# 2026-12-17 総司令「これから乗る経路の選択がもっと簡単に」「路線図が読み出せない」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
h=datetime.datetime.now().hour
P0={'train':True,'menu2':{'tabs':[{'n':'鉄道','g':[{'n':'乗車','i':['#b-train','#b-trp']}]},{'n':'その他','g':[{'n':'設定','i':['#b-set']}]}],'hide':[]},
 'trPat':[{'id':1,'name':'通勤 行き','from':'東船橋','via':[],'to':'品川','lines':[],'use':[],'dur':{}},
          {'id':2,'name':'通勤 帰り','from':'品川','via':[],'to':'東船橋','lines':[],'use':[{'w':0,'h':h,'la':35.694,'lo':139.98,'rev':False},{'w':1,'h':h,'la':35.694,'lo':139.98,'rev':False}],'dur':{}}],
 'trRoute':{'from':'東船橋','via':[],'to':'品川','pid':1,'rev':False,'i':0,'start':0}}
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
    await pg.add_init_script("localStorage.setItem('cockpitnav',JSON.stringify(%s))"%json.dumps(P0,ensure_ascii=False))
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800)
    await pg.evaluate("document.getElementById('go').click()");await pg.wait_for_timeout(300)
    J=pg.evaluate
    k=await J("[...document.querySelectorAll('.pg[data-p=u0] [data-mk]')].map(e=>e.dataset.mk).join(',')")
    print('OK menuMig' if k.startswith('#b-train,#b-trsel,#b-rlsch,#b-trp') else 'NG menuMig %s'%k)
    await J("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.694,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})");await pg.wait_for_timeout(300)
    await J("document.querySelector('#trn [data-trselbtn]').click()")
    L=await J("[document.getElementById('sh-trsel').hidden,[...document.querySelectorAll('#trsel-list [data-tsel]')].map(e=>e.textContent).join('|')].join(';')")
    print('OK starFirst' if L.startswith('false;⭐ 通勤 帰り') else 'NG starFirst %s'%L)
    j={'elements':[{'type':'relation','id':9,'tags':{'name':'JR総武線（快速）'},'members':[{'type':'way','ref':5},{'type':'way','ref':6}]},{'type':'node','id':1,'lat':35.70,'lon':139.98,'tags':{'railway':'station','name':'船橋'}},{'type':'way','id':5,'geometry':[{'lat':35.69,'lon':139.97},{'lat':35.70,'lon':139.99}],'tags':{'railway':'rail'}}]}
    r=await J("(d=>[Object.keys(d.W).join(','),(d.W[5]||{rels:[]}).rels.join(','),d.R[9].ways.join(',')].join(';'))(__qa.rlParse(%s))"%json.dumps(j,ensure_ascii=False))
    print('OK rlMembers' if r=='5;9;5' else 'NG rlMembers %s'%r)
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
