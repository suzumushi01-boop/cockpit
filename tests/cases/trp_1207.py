import os,asyncio,json
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
# 2026-12-07 総司令：乗換駅（欄が増える）・パターン（往復・寄り道）・寝過ごし・乗換先の遅延・提案・いつもより遅い・見合わせの代わり・WXの表示選択・Pの取り消し
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    pg=await (await b.new_context(viewport={'width':874,'height':402},has_touch=True)).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    async def route(r):
      u=r.request.url
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(800);E=pg.evaluate
    # 経路シート：乗換駅を入れると欄が増える・保存・帰り
    v=await E("""(()=>{document.getElementById('b-train').click();document.getElementById('b-trp').click();const B=document.getElementById('trp-body'),ch=(el,v)=>{el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}))};
      const n0=B.querySelectorAll('[data-trv]').length;ch(B.querySelector('[data-trf=from]'),'船橋');ch(B.querySelector('[data-trv="0"]'),'西船橋');const n1=B.querySelectorAll('[data-trv]').length;
      ch(B.querySelector('[data-trv="1"]'),'秋葉原');const s1=B.querySelector('[data-trk="1"]');s1.value='stop';s1.dispatchEvent(new Event('change',{bubbles:true}));ch(document.getElementById('tr-goal'),'東京駅');
      const nmI=document.getElementById('trp-name');nmI.value='通勤';nmI.dispatchEvent(new Event('change',{bubbles:true}));document.getElementById('trp-save').click();const pat=__qa.pat()[0];
      document.getElementById('trp-rev').click();const r=__qa.route();return{n0,n1,pat:pat&&[pat.from,pat.via.map(x=>x.n+':'+x.k).join(','),pat.to].join('|'),rev:[r.from,r.via.map(x=>x.n).join(','),r.to].join('|'),t:__qa.trTargets().map(x=>x.n+':'+x.k).join(',')}})()""")
    print('OK routeSheet' if v['n0']==1 and v['n1']==2 and v['pat']=='船橋|西船橋:tr,秋葉原:stop|東京' and v['rev']=='東京|秋葉原,西船橋|船橋' and v['t']=='秋葉原:stop,西船橋:tr,船橋:goal' else 'NG routeSheet %s'%v)
    # 呼び出し（行き）→ 乗換の駅の手前・着いたら次へ・寝過ごし
    k=await E("""(()=>{window.__vLog=[];const q=window.__qa,P=q.pat()[0];q.trLoad(P,false);const S=(o)=>q.trSet(Object.assign({rels:[],tr:[],near:[],seq:[],at:null,pv:null,nx:null},o));
      S({nx:{name:'西船橋',d:3000}});const a=__vLog.slice();S({at:{name:'西船橋',d:50}});const i1=q.route().i;
      S({nx:{name:'秋葉原',d:4000}});document.querySelector('#trn')&&0;const spd=0;return{a,i1,log:__vLog.slice()}})()""")
    ok=any('次は、乗換の駅、西船橋' in x for x in k['a']) and k['i1']==1 and any('西船橋に着きました。乗り換え' in x for x in k['log']) and any('次は、寄り道の駅、秋葉原' in x for x in k['log'])
    print('OK notify' if ok else 'NG notify %s'%k)
    m=await E("""(async()=>{window.__vLog=[];const q=window.__qa;await new Promise(r=>setTimeout(r,10));const sp=Object.getOwnPropertyDescriptor;
      q.gpsSpd&&0;return 1})()""")
    # 寝過ごし：速さが必要なので、st.spd を QA から上げて確認
    ms=await E("""(()=>{window.__vLog=[];const q=window.__qa;q.setSpd&&q.setSpd(40);q.trSet({rels:[],tr:[],near:[],seq:[],at:null,nx:{name:'神田',d:900},pv:{name:'秋葉原',d:600}});return __vLog.slice()})()""")
    print('OK missed' if any('秋葉原を過ぎました' in x for x in ms) else 'NG missed %s'%ms)
    # 提案：同じ曜日・時刻・場所で使ったパターン
    sg=await E("""(()=>{const q=window.__qa;q.setGps(true);q.route().via=[];q.route().to='';q.trSugReset();q.trSuggest();q.setGps(false);const u=document.getElementById('undo');return{h:u.hidden,t:u.textContent}})()""")
    print('OK suggest' if not sg['h'] and '通勤' in sg['t'] and '使う' in sg['t'] else 'NG suggest %s'%sg)
    # 見合わせ：代わりの路線・歩き/タクシーの目安・乗換アプリ
    al=await E("""(()=>{window.__vLog=[];const q=window.__qa;q.setGps(true);
      q.mockRail({R:{1:{id:1,name:'JR総武線',ways:[10]},2:{id:2,name:'京成本線',ways:[20]}},W:{10:{g:[[35.682,139.768],[35.6825,139.7685]]},20:{g:[[35.684,139.771],[35.6841,139.7711]]}},S:[{name:'船橋',lat:35.682,lon:139.768},{name:'京成船橋',lat:35.684,lon:139.771},{name:'東京',lat:35.70,lon:139.98}],seq:99},[{name:'JR総武線',lv:2,text:'運転見合わせ'}]);
      q.route().to='東京';q.trSet({rels:[1],tr:[],near:[],seq:[],at:null,nx:null,pv:null});const h=document.getElementById('trn').innerHTML;q.setGps(false);return{h,log:__vLog.slice()}})()""")
    ok='京成本線' in al['h'] and '京成船橋' in al['h'] and 'タクシー' in al['h'] and 'transit.yahoo.co.jp/search' in al['h'] and any('運転見合わせです' in x for x in al['log'])
    print('OK alt' if ok else 'NG alt %s'%al)
    # 自動で付いたPを取り消す
    pk=await E("""(()=>{const q=window.__qa;q.setGps(true);q.fxParkTest();document.getElementById('b-park').click();const a=!!JSON.parse(localStorage.getItem('cockpitnav')).park;
      q.undoShow('駐車位置を自動で記録しました');document.getElementById('undo-b').click();q.setGps(false);return{a,b:JSON.parse(localStorage.getItem('cockpitnav')).park||null}})()""")
    print('OK parkUndo' if pk['a'] and pk['b'] is None else 'NG parkUndo %s'%pk)
    # WX：表示するグラフをチェックで選ぶ
    w=await E("""(async()=>{document.getElementById('b-wxg').click();await new Promise(r=>setTimeout(r,300));document.getElementById('wxg-pick').click();const sel=document.getElementById('wxg-sel');
      const n=sel.querySelectorAll('input').length,on=[...sel.querySelectorAll('input')].filter(i=>i.checked).length;const i=sel.querySelector('[data-wxc=wc-uv]');i.checked=true;i.dispatchEvent(new Event('change',{bubbles:true}));
      const g=getComputedStyle(document.getElementById('wxg-grid'));return{n,on,show:JSON.parse(localStorage.getItem('cockpitnav')).wxShow,oy:g.overflowY}})()""")
    print('OK wxPick' if w['n']==9 and w['on']==5 and w['show']==['wc-rain','wc-wind','wc-dew','wc-hum','wc-uv','wc-pres'] and w['oy']=='auto' else 'NG wxPick %s'%w)
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
