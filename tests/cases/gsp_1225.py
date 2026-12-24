import os,asyncio,json,base64,time
from urllib.parse import unquote,urlparse
# 2026-12-25 総司令「国土地理院の写真を、よく通る道の周りだけ OneDrive で共有。アップロードは各端末が細々と、ダウンロードは毎日はじめて開いたときに一斉に」
from playwright.async_api import async_playwright
H=open(os.environ['QA_INDEX'],encoding='utf-8').read()
JPG=b'\xff\xd8\xff\xe0FAKEJPEG\xff\xd9'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('QA_CHROME') or None,args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':390,'height':844});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    S={'files':{},'put':[],'del':[],'gsi':0,'other':[]}
    async def route(r):
      u=r.request.url;m=r.request.method;h={'Access-Control-Allow-Origin':'*'}
      if u.startswith('https://app/'):return await r.fulfill(body=H,content_type='text/html')
      if 'leaflet.js' in u:return await r.fulfill(path=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',content_type='application/javascript')
      if 'cyberjapandata.gsi.go.jp/xyz/seamlessphoto/' in u:S['gsi']+=1;return await r.fulfill(body=JPG,content_type='image/jpeg',headers=h)
      if 'graph.microsoft.com' in u and '/Apps/CockpitNav/tiles' in u:
        pth=unquote(urlparse(u).path.split('root:',1)[1])
        if pth.endswith(':/children'):return await r.fulfill(body=json.dumps({'value':[{'name':n.split('/')[-1],'size':len(v)} for n,v in S['files'].items()]}),content_type='application/json')
        if m=='DELETE':S['del'].append(pth);S['files'].pop(pth,None);return await r.fulfill(status=204,body='')
        f=pth[:-len(':/content')]
        if m=='PUT':S['put'].append(f);S['files'][f]=r.request.post_data;return await r.fulfill(status=201,body='{}',content_type='application/json')
        return await r.fulfill(body=S['files'][f],content_type='application/json') if f in S['files'] else await r.fulfill(status=404,body='{}')
      if 'graph.microsoft.com' in u:S['other'].append(u);return await r.fulfill(status=404,body='{}')
      return await r.abort()
    await pg.route('**/*',route);await pg.goto('https://app/?qa=1');await pg.wait_for_timeout(900);E=pg.evaluate
    await E("window.__odTest({tk:async()=>'tok',acct:{username:'x'}})")
    # 1. 交差点の周りを「置く予定」に入れ、まとめて1つの包みで置く（国土地理院の写真だけ）
    await E("__qa.gspAdd(35.70,140.00)");pend=await E("JSON.parse(localStorage.getItem('gspPend')).length")
    await E("__qa.gspUp(true)");await pg.wait_for_timeout(300)
    pk=[f for f in S['put'] if '/tiles/gsi-' in f]
    J=json.loads(S['files'][pk[0]]) if pk else {}
    print('OK upload' if pend==19 and len(pk)==1 and len(J.get('tiles',{}))==19 and S['gsi']==19 and base64.b64decode(list(J['tiles'].values())[0])==JPG else 'NG upload %s %s %s'%(pend,pk,S['gsi']))
    left=await E("JSON.parse(localStorage.getItem('gspPend')).length");sent=await E("JSON.parse(localStorage.getItem('gspSent')).length")
    await E("__qa.gspAdd(35.70,140.00)");again=await E("JSON.parse(localStorage.getItem('gspPend')).length")
    print('OK noDup' if left==0 and sent==19 and again==0 else 'NG noDup %s %s %s'%(left,sent,again))   # 一度置いた画像は二度置かない
    # 2. ほかの端末の包みを、毎日はじめての取り込みで入れる。60日より古い包みは消す
    today=time.strftime('%Y%m%d');old=time.strftime('%Y%m%d',time.localtime(time.time()-70*86400))
    tiles={'18/232831/103221':base64.b64encode(JPG).decode()}
    S['files']['/Apps/CockpitNav/tiles/gsi-%s-other-a.json'%today]=json.dumps({'app':'cockpit-nav-gsitiles','ver':1,'dev':'other','tiles':tiles})
    S['files']['/Apps/CockpitNav/tiles/gsi-%s-other-b.json'%old]=json.dumps({'tiles':{}})
    await E("localStorage.removeItem('gspDay')");await E("__qa.gspDown()");await pg.wait_for_timeout(300)
    inC=await E("caches.open('cn-tiles-v1').then(c=>c.match('https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/18/232831/103221.jpg')).then(r=>r?r.headers.get('Content-Type'):null)")
    print('OK download' if inC=='image/jpeg' else 'NG download %s'%inC)
    print('OK oldDeleted' if any('other-b' in d for d in S['del']) else 'NG oldDeleted %s'%S['del'])
    # 同じ日の2回目は取り込みに行かない
    n0=len(S['put']);S['files']['/Apps/CockpitNav/tiles/gsi-%s-other-c.json'%today]=json.dumps({'tiles':{'18/1/1':base64.b64encode(JPG).decode()}})
    await E("__qa.gspDown()");await pg.wait_for_timeout(200)
    c2=await E("caches.open('cn-tiles-v1').then(c=>c.match('https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/18/1/1.jpg')).then(r=>!!r)")
    print('OK oncePerDay' if not c2 else 'NG oncePerDay')
    # Esri・Google の写真は置かない（置く包みの中身はすべて国土地理院の z16〜18）
    print('OK gsiOnly' if all(k.split('/')[0] in ('16','17','18') for k in J.get('tiles',{})) and not any('etile' in f or 'gtile' in f for f in S['put']) else 'NG gsiOnly')
    print('OK setting' if await E("document.getElementById('gsp-on').checked") and '共有ずみ' in await E("document.getElementById('gsp-st').textContent") else 'NG setting')
    print('ERR',errs[:2]);await b.close()
asyncio.run(main())
