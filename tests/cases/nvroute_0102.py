import os,asyncio,json
# 2027-01-02 総司令「目的地を決めるとき、経由地や使いたい道を選べるように。経由地はお気に入りからも。住所やフリーワード検索にも」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':390,'height':844})).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]));seen=[]
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'router.project-osrm.org/route' in u:
        seen.append(u);pts=u.split('/driving/')[1].split('?')[0].split(';');co=[[float(x.split(',')[0]),float(x.split(',')[1])] for x in pts]
        legs=[{'distance':1000,'duration':120,'steps':[]} for _ in range(len(co)-1)]
        return await r.fulfill(body=json.dumps({'code':'Ok','routes':[{'distance':1000*len(legs),'duration':120*len(legs),'geometry':{'type':'LineString','coordinates':co},'legs':legs}]}),content_type='application/json')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("document.getElementById('go').click()");await pg.wait_for_timeout(300);await E("__qa.nvQ()");await pg.wait_for_timeout(300)
    v=await E("""(()=>{const s=__qa.stQ;s.gps=true;s.lat=35.70;s.lon=139.98;s.trk=0;s.spd=0;const F=__qa.favsQ();F.length=0;F.push({id:1,name:'自宅',lat:35.71,lon:139.99,cat:0},{id:2,name:'洗車場A',lat:35.72,lon:140.00,cat:2},{id:3,name:'職場',lat:35.62,lon:139.74,cat:1});
      document.querySelector('#nvbar [data-nv=route]').click();const o=!document.getElementById('nv-route').hidden;const dis=document.querySelector('[data-nvrgo]').disabled;
      document.querySelector('[data-nvrq="1"]').click();const d=__qa.nvRQ().dest&&__qa.nvRQ().dest.name;
      document.querySelector('[data-nvrp="v"]').click();const favRows=document.querySelectorAll('#nv-routeb [data-nvrs^=f]').length;
      document.querySelector('#nv-routeb [data-nvrs="f1"]').click();
      document.querySelector('[data-nvrp="v"]').click();document.querySelector('#nv-routeb [data-nvrs="c"]').click();
      const v1=__qa.nvRQ().via.map(x=>x.name).join('|');document.querySelector('[data-nvru="1"]').click();const v2=__qa.nvRQ().via.map(x=>x.name).join('|');
      document.querySelector('[data-nvrp="road"]').click();const ph=document.getElementById('nvr-q').placeholder;document.querySelector('[data-nvrb]').click();
      const w0=!!__qa.pref().rcWide;document.querySelector('[data-nvrc=rcWide]').click();const w1=!!__qa.pref().rcWide;document.querySelector('[data-nvrc=rcWide]').click();
      return[o,dis,d,favRows,v1,v2,ph.includes('国道'),w0!==w1,!document.querySelector('[data-nvrgo]').disabled]})()""")
    ok=v[0] and v[1] and v[2]=='職場' and v[3]==3 and v[4]=='洗車場A|地図で選んだ場所' and v[5]=='地図で選んだ場所|洗車場A' and v[6] and v[7] and v[8]
    print('OK picker' if ok else 'NG picker %s'%v)
    await E("document.querySelector('[data-nvrgo]').click()");await pg.wait_for_timeout(1200)
    g=await E("(()=>({hid:document.getElementById('nv-route').hidden}))()")
    n=len(seen[-1].split('/driving/')[1].split('?')[0].split(';')) if seen else 0
    print('OK via4' if n==4 and g['hid'] else 'NG via4 %s %s'%(n,g))
    q=await E("(()=>{const r=__qa.nvVoiceQ('経由地を追加');return[r,!document.getElementById('nv-route').hidden,__qa.nvRQ().pk&&__qa.nvRQ().pk.k]})()")
    print('OK voice' if q[0] and q[1] and q[2]=='v' else 'NG voice %s'%q)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
