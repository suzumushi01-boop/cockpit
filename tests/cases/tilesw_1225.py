import os,subprocess,json
# 2026-12-25 総司令「動きがゆっくりになるから、キャッシュに画像をかなり残しておけるといい」：地図の画像だけをためる（アプリ本体はためない）
JS=r"""
const fs=require('fs');const src=fs.readFileSync(process.argv[1],'utf8');const L={};const store=new Map();
const cache={match:async(r)=>store.get(typeof r==='string'?r:r.url)||undefined,put:async(r,res)=>{store.set(typeof r==='string'?r:r.url,res)},keys:async()=>[...store.keys()].map(u=>({url:u})),delete:async(r)=>store.delete(r.url||r)};
global.caches={open:async()=>cache,delete:async()=>{store.clear();return true}};
let net=0;global.fetch=async(r)=>{net++;return new Response('img',{status:200,headers:{'Content-Type':'image/png'}})};
global.self={addEventListener:(k,f)=>{L[k]=f},skipWaiting(){},clients:{claim(){}}};
eval(src);
async function ev(url){let p=null;L.fetch({request:new Request(url),respondWith:x=>{p=x}});if(!p)return 'pass';await p;return 'handled'}
(async()=>{const o={};
 o.gsi1=await ev('https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/17/116500/51600.jpg');const n1=net;
 o.gsi2=await ev('https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/17/116500/51600.jpg');o.cached=net===n1;
 o.html=await ev('https://suzumushi01-boop.github.io/cockpit/index.html');
 o.style=await ev('https://tiles.openfreemap.org/styles/liberty');
 o.etile=await ev('https://cockpit-ac.suzumushi03.workers.dev/etile/17/1/2?t=x');
 o.api=await ev('https://cockpit-ac.suzumushi03.workers.dev/gquota');
 console.log(JSON.stringify(o))})();
"""
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','tile-sw.js')
r=subprocess.run(['node','-e',JS,p],capture_output=True,text=True)
try:o=json.loads(r.stdout.strip().splitlines()[-1])
except Exception:print('ERR',[r.stderr[:300]]);raise SystemExit
print('OK tiles' if o['gsi1']=='handled' and o['cached'] and o['etile']=='handled' else 'NG tiles %s'%o)
# 2027-01-01 圏外対応：地図の決まり（スタイル）も6時間ためる（圏外では古くても使う）ようにしたので、style は handled が正しい
print('OK notApp' if o['html']=='pass' and o['style']=='handled' and o['api']=='pass' else 'NG notApp %s'%o)
print('ERR []')
