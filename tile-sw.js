/* Cockpit Nav 地図画像のため置き（Service Worker）
   2026-12-25 総司令「動きがゆっくりになるから、キャッシュに画像をかなり残しておけるといいね」
   ・地図の画像（タイル）だけを端末にためて、次からはためた物を先に使う。アプリ本体（index.html など）は一切ためない（新しい版がすぐ届くように）
   ・国土地理院・OpenFreeMap の画像は30日、Esri・Google（中継経由）の画像は各社の決まりに合わせて1日でためた物を捨てる
   ・ためる枚数は最大 8000 枚。超えたら古い順に捨てる */
const C='cn-tiles-v1',MAX=12000;   // 中身の見えない画像は時刻の分と2つ使う
const rule=u=>{
  if(u.hostname==='cyberjapandata.gsi.go.jp'&&/^\/xyz\//.test(u.pathname))return 30*864e5;
  if(u.hostname==='tiles.openfreemap.org'&&/\.(pbf|mvt|png|jpg|webp)$/.test(u.pathname))return 30*864e5;
  if(u.hostname==='tiles.openfreemap.org'&&(/^\/(styles|planet)(\/|$)/.test(u.pathname)||/\.json$/.test(u.pathname)))return 6*36e5;   // 2027-01-01 地図の決まり・記号の表：6時間（圏外では古くても使う）
  if(/\.workers\.dev$/.test(u.hostname)&&/^\/(etile|gtile)\//.test(u.pathname))return 864e5;
  return 0};
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
let puts=0;
async function trim(){try{const c=await caches.open(C),k=await c.keys();if(k.length>MAX)for(const r of k.slice(0,k.length-MAX))await c.delete(r)}catch(e){}}
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;let u;try{u=new URL(r.url)}catch(_){return}const age=rule(u);if(!age)return;
  e.respondWith((async()=>{const c=await caches.open(C);const hit=await c.match(r,{ignoreVary:true});
    if(hit){let t=+hit.headers.get('x-cn-at')||0;if(!t&&hit.type==='opaque'){const m=await c.match(r.url+(r.url.includes('?')?'&':'?')+'__cnat');t=m?+(await m.text())||0:0}if(Date.now()-t<age)return hit}
    try{const res=await fetch(r);if(res&&(res.ok||res.type==='opaque')){const h=new Headers(res.type==='opaque'?{}:res.headers);h.set('x-cn-at',String(Date.now()));
        const body=res.type==='opaque'?null:await res.clone().blob();
        if(body){await c.put(r,new Response(body,{status:res.status,statusText:res.statusText,headers:h}));if(++puts%200===0)trim()}
        else if(res.type==='opaque'){await c.put(r,res.clone());await c.put(r.url+(r.url.includes('?')?'&':'?')+'__cnat',new Response(String(Date.now())));if(++puts%200===0)trim()}}   // 中身の見えない画像は、ためた時刻を別に置く
      return res}
    catch(err){if(hit)return hit;throw err}})())});
self.addEventListener('message',e=>{const d=e.data||{};
  if(d.t==='count')caches.open(C).then(c=>c.keys()).then(k=>e.source&&e.source.postMessage({t:'count',n:k.length})).catch(()=>{});
  if(d.t==='clear')caches.delete(C).then(()=>e.source&&e.source.postMessage({t:'count',n:0}))});
