# 2027-01-01 無料枠の月は、アプリと同じ太平洋時間の今月にする（決め打ちの 2026-12 だと月が替わると落ちる）
import os,asyncio,json
# 2026-12-22 総司令「Googleは節約しながらも有料や高速料金が分かるとありがたい。運行予定にした時点でまず測る。ナビで通ることを決めた時に測る。
#   有料や高速を使用した場合は時間と料金、使用しなかった場合は時間。渋滞予測を鑑みておすすめ。出発時間を変えれば…どの程度変えたらいいか」
#   「ルートの高速料金・出口の比べっこ・渋滞と合わせて（手前で降りる）も入れて」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
OVP={'elements':[
 {'type':'node','id':1,'lat':35.465,'lon':139.875,'tags':{'highway':'motorway_junction','name':'奥IC'}},
 {'type':'node','id':2,'lat':35.500,'lon':139.900,'tags':{'highway':'motorway_junction','name':'手前IC'}},
 {'type':'node','id':3,'lat':35.501,'lon':139.901,'tags':{'highway':'motorway_junction','name':'手前IC'}},
 {'type':'node','id':4,'lat':35.480,'lon':139.880,'tags':{'highway':'motorway_junction','name':'海JCT'}}]}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':844,'height':390})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    st={'gapi':[]}
    async def route(r):
      u=r.request.url;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if '/gquota' in u:
        A={k:{'used':0,'limit':v,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')} for k,v in {'gplace':1000,'groute':5000,'gtoll':1000,'gnear':5000,'gtext':5000}.items()}
        return await r.fulfill(body=json.dumps({**A['gplace'],'all':A,'needAuth':False}),content_type='application/json',headers=h)
      if '/gapi' in u:
        d=json.loads(r.request.post_data);st['gapi'].append(d);k=d['kind']
        if k=='gtoll':
          o=d['o'];dd=d['d']
          if abs(dd[0]-35.501)<0.002:data={'routes':[{'distanceMeters':30000,'duration':'2100s','staticDuration':'2000s','travelAdvisory':{'tollInfo':{'estimatedPrice':[{'currencyCode':'JPY','units':'900'}]}}}]}
          elif abs(dd[0]-35.465)<0.002:data={'routes':[{'distanceMeters':36000,'duration':'2400s','staticDuration':'2300s','travelAdvisory':{'tollInfo':{'estimatedPrice':[{'currencyCode':'JPY','units':'1500'}]}}}]}
          else:data={'routes':[{'distanceMeters':40000,'duration':'2700s','staticDuration':'2600s','travelAdvisory':{'tollInfo':{'estimatedPrice':[{'currencyCode':'JPY','units':'1240'}]}}}]}
        elif k=='groute' and d.get('avoid'):
          dep=d.get('dep') or ''
          base=st.get('dep0')
          if dep and base is None:st['dep0']=dep
          # 下道：基本 75分（渋滞+25分）。出発を60分遅らせると 50分
          late=False
          if dep and st.get('dep0') and dep!=st['dep0']:
            from datetime import datetime
            t=lambda x:datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
            late=(t(dep)-t(st['dep0']))>=3000
          data={'routes':[{'distanceMeters':35000,'duration':'3000s' if late else '4500s','staticDuration':'3000s'}]}
        elif k=='groute':
          o=d['o']
          if abs(o[0]-35.501)<0.002:data={'routes':[{'distanceMeters':5000,'duration':'900s','staticDuration':'500s'}]}
          else:data={'routes':[{'distanceMeters':2000,'duration':'300s','staticDuration':'300s'}]}
        else:data={}
        n=len([x for x in st['gapi'] if x['kind']==k])
        return await r.fulfill(body=json.dumps({'kind':k,'data':data,'used':n,'limit':1000 if k=='gtoll' else 5000,'month':__import__('datetime').datetime.now(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')}),content_type='application/json',headers=h)
      if 'motorway_junction' in u:return await r.fulfill(body=json.dumps(OVP),content_type='application/json',headers=h)
      return await r.abort()
    await pg.route('**/*',route)
    await pg.add_init_script("if(!sessionStorage.getItem('i')){localStorage.setItem('cockpitnav',JSON.stringify({gplace:true}));sessionStorage.setItem('i',1)}")
    await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900)
    E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(200)
    await E("__qa.gpsOk({timestamp:Date.now(),coords:{latitude:35.70,longitude:139.98,accuracy:5,altitude:5,speed:0,heading:0}})")
    await E("__qa.gqFetch()");await pg.wait_for_timeout(200)
    labs=await E("['b-tcmp','b-tpay','b-tval','b-icx'].map(i=>document.getElementById(i).textContent)")
    print('OK buttons' if labs==['💴 高速と下道 ON','支払い ETC','時間の値打ち 30円/分','🛣 出口を比べる'] else 'NG buttons %s'%labs)
    # 運行予定を保存した時点で測る（明日の8時出発・渋滞予測）
    await E("""(()=>{const d=new Date(Date.now()+864e5),ds=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
      localStorage.setItem('cockpitnav-plans',JSON.stringify([]));document.getElementById('b-plan').click();document.getElementById('pl-new-car').click();
      document.getElementById('pl-date').value=ds;document.getElementById('pl-time').value='08:00';document.getElementById('pl-title').value='海へ';})()""")
    await E("__qa.plAll&&0");
    await E("""(()=>{const s=document.getElementById('pl-favs');})()""")
    # 行き先を直接入れる（検索の代わり）
    await E("""(()=>{const b=document.createElement('button');})()""")
    await E("""(()=>{const P=__qa.plEdSet?0:0})()""")
    await E("""(async()=>{const A=[{id:7,kind:'car',date:document.getElementById('pl-date').value,time:'08:00',title:'海へ',stops:[{name:'海ほたる',lat:35.40,lon:139.80}],from:null}];localStorage.setItem('cockpitnav-plans',JSON.stringify(A))})()""")
    await E("document.querySelector('[data-pledit=\"7\"]')||document.getElementById('b-plan').click()");await pg.wait_for_timeout(100)
    await E("document.getElementById('b-plan').click()");await pg.wait_for_timeout(100)
    await E("document.querySelector('[data-pledit=\"7\"]').click()");await pg.wait_for_timeout(100)
    await E("document.getElementById('pl-save').click()");await pg.wait_for_timeout(1500)
    c=await E("__qa.plAll()[0].cmp")
    ks=[x['kind']+(':avoid' if x.get('avoid') else '')+(':dep' if x.get('dep') else '') for x in st['gapi']]
    ok=c and c['tT']==45 and c['fee']==1240 and c['tN']==75 and c['lateN']==25 and c['rec']=='low' and '1分あたり約41円（目安 30円/分）' in c['why'] and c['best'] and c['best']['m']==60 and c['best']['t']==50
    print('OK planCmp' if ok and ks.count('gtoll:dep')==1 and ks[0] in ('gtoll:dep','groute:avoid:dep') else 'NG planCmp %s %s'%(c,ks))
    row=await E("document.getElementById('pl-list').textContent")
    print('OK planRow' if '高速 約45分・1,240円／下道 約75分 → 下道' in row and '出発を60分遅らせる' in row else 'NG planRow %s'%row[-300:])
    # レポート：同じ問い合わせはアーカイブを使い、回数を使わない
    n0=len(st['gapi'])
    await E("__qa.plReport(__qa.plAll()[0])");await pg.wait_for_timeout(1500)
    t=await E("document.getElementById('prep-body').textContent")
    n1=len([x for x in st['gapi'][n0:] if x['kind']=='gtoll'])
    print('OK report' if '高速・有料と下道' in t and '1,240円' in t and 'おすすめ：下道' in t and '出発を60分遅らせると、下道で約50分（25分短く）' in t and n1==0 else 'NG report %s %s'%(n1,t[:400]))
    # 値打ちを50円/分にすると高速をすすめる（1240円÷30分＝41円/分）
    await E("document.getElementById('b-tval').click()")
    v=await E("document.getElementById('b-tval').textContent")
    c2=await E("__qa.plCmp(__qa.plAll()[0])")
    print('OK value' if v=='時間の値打ち 50円/分' and c2['rec']=='hi' else 'NG value %s %s'%(v,c2.get('rec')))
    # ナビを始めた時：5km未満は測らない
    n0=len(st['gapi'])
    await E("__qa.navCmp({name:'近所',lat:35.701,lon:139.981})");await pg.wait_for_timeout(300)
    print('OK nearSkip' if len(st['gapi'])==n0 else 'NG nearSkip')
    await E("__qa.navCmp({name:'遠く',lat:35.30,lon:139.50})");await pg.wait_for_timeout(500)
    c3=await E("window.__tcLast")
    print('OK navCmp' if c3 and c3['tT']==45 and c3['fee']==1240 and c3.get('dep')==0 else 'NG navCmp %s'%c3)
    # 支払いを ETC2.0 に
    await E("document.getElementById('b-tpay').click()")
    await E("__qa.navCmp({name:'遠く2',lat:35.31,lon:139.51})");await pg.wait_for_timeout(500)
    g=[x for x in st['gapi'] if x['kind']=='gtoll'];print('OK pay' if g[-1].get('pay')=='etc2' and g[-1]['d']==[35.31,139.51] else 'NG pay %s'%g[-1])
    # 出口の比べっこ
    await E("__qa.exCmp({name:'海ほたる',lat:35.40,lon:139.80})");await pg.wait_for_timeout(1500)
    t=await E("document.getElementById('prep-body').textContent")
    ex=[x['d'] for x in st['gapi'] if x['kind']=='gtoll'][-2:]
    ok='いちばん早いのは 奥IC' in t and '手前の 手前IC で降りると 600円 安く、5分遅いだけ' in t and '海JCT' not in t and '渋滞' in t
    print('OK exits' if ok and len(ex)==2 else 'NG exits %s %s'%(ex,t[:500]))
    # OFF なら測らない
    await E("document.getElementById('b-tcmp').click()");n0=len(st['gapi'])
    await E("__qa.navCmp({name:'遠く3',lat:35.2,lon:139.4})");await pg.wait_for_timeout(300)
    print('OK off' if len(st['gapi'])==n0 else 'NG off')
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
