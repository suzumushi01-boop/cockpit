// Cockpit Nav 航空機データ中継（Cloudflare Workers）
// adsb.lol / airplanes.live の公開航空機位置を、ブラウザのアプリに渡す（10秒キャッシュ）
// /delay で鉄道の遅延情報も中継する
// /ovp で信号と規制（OpenStreetMap の Overpass）を中継する（12時間キャッシュ。信号・規制の問い合わせだけ受け付ける）
const OVP = ['https://overpass-api.de/api/interpreter', 'https://overpass.osm.jp/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter'];
const ORIGIN = '*';
export default {
  async fetch(req, env, ctx) {
    const cors = { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type, X-CN-Token', 'Vary': 'Origin' };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    const u = new URL(req.url);
    // 鉄道の遅延情報（鉄道com の情報をまとめた公開JSON）を中継（60秒キャッシュ）
    if (u.pathname === '/delay') {
      const key = new Request('https://cache.local/delay');
      const cache = caches.default;
      let res = await cache.match(key);
      if (!res) {
        try {
          const r = await fetch('https://tetsudo.rti-giken.jp/free/delay.json', { headers: { 'User-Agent': 'cockpit-nav-relay' } });
          if (!r.ok) throw new Error('upstream ' + r.status);
          res = new Response(await r.text(), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=60' } });
          ctx.waitUntil(cache.put(key, res.clone()));
        } catch (e) {
          return new Response(JSON.stringify({ error: 'upstream' }), { status: 502, headers: { ...cors, 'Content-Type': 'application/json' } });
        }
      }
      const out = new Response(res.body, res);
      for (const [k, v] of Object.entries(cors)) out.headers.set(k, v);
      return out;
    }
    // 2026-12-13 総司令「信号が出ない」：公開の Overpass が混んでいてアプリから直接取れない → ここで取って12時間ためる
    // 2026-12-21 総司令「表示する飛行機の種類の中に ISS とか気象衛星とか人工衛星も選べるように」：
    //   CelesTrak の軌道要素（TLE）を中継する（6時間キャッシュ）。決めたグループだけ受け付ける
    // 2026-12-21 総司令「Google にする。エンタープライズ。無料枠を上限に設定。枠が後何回あるかを一番上に表示」：
    //   Google Places API（New）の Text Search を、ここで中継する（キーはアプリに入れず、Cloudflare の秘密の値 GPLACES_KEY に置く）
    //   毎月の回数を Durable Object（QUOTA）で数え、GPLACES_LIMIT（初期 1000＝Enterprise の無料分）に達したら Google に問い合わせない（月は米国太平洋時間で区切る）
    // 2026-12-21 総司令「本番にはパスワードを入れないと入れない。ゲスト版はたなのデータと無関係」：
    //   パスワードは Cloudflare の秘密の値 COCKPIT_PASS（GitHub の Secrets から渡す）。合えば本番のしるし（トークン）を返す
    //   COCKPIT_PASS があるときは、Google の回数（本番の無料分）はしるしを持つ端末だけが使える。間違いは1時間に20回まで
    if (u.pathname === '/auth') {
      const J = (o, st) => new Response(JSON.stringify(o), { status: st || 200, headers: { ...cors, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
      if (req.method !== 'POST') return J({ error: 'method' }, 405);
      if (!env.COCKPIT_PASS || !env.QUOTA) return J({ error: 'nopass' }, 503);
      const fail = env.QUOTA.get(env.QUOTA.idFromName('authfail'));
      const f = await (await fail.fetch('https://q/get?per=hour&limit=20')).json();
      if (f.used >= 20) return J({ error: 'busy' }, 429);
      let p = '';
      try { p = String(((await req.json()) || {}).p || '').slice(0, 200); } catch (e) { }
      if (p && await same(await sha(p), await sha(env.COCKPIT_PASS))) return J({ token: await ownerTok(env) });
      await fail.fetch('https://q/take?per=hour&limit=20');
      return J({ error: 'wrong' }, 401);
    }
    if (u.pathname === '/gquota' || u.pathname === '/gplace') {
      const J = (o, st) => new Response(JSON.stringify(o), { status: st || 200, headers: { ...cors, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
      const limit = glim(env, 'gplace');
      if (!env.GPLACES_KEY || !env.QUOTA) return J({ error: 'nokey', limit, used: 0 }, 503);
      const stub = env.QUOTA.get(env.QUOTA.idFromName('gplace'));
      const owner = await ownerOk(req, env);
      if (u.pathname === '/gquota') {
        const all = {};
        for (const k of Object.keys(GK)) all[k] = await (await env.QUOTA.get(env.QUOTA.idFromName(k)).fetch('https://q/get?limit=' + glim(env, k))).json();
        return J({ ...all.gplace, all, needAuth: !owner });
      }
      if (!owner) return J({ error: 'auth', limit }, 401);
      const q = (u.searchParams.get('q') || '').trim().slice(0, 100);
      const la = +u.searchParams.get('lat'), lo = +u.searchParams.get('lon');
      if (!q) return J({ error: 'noq' }, 400);
      const t = await (await stub.fetch('https://q/take?limit=' + limit)).json();
      if (!t.ok) return J({ error: 'limit', ...t }, 429);
      try {
        const body = { textQuery: q, languageCode: 'ja', regionCode: 'JP', pageSize: 8 };
        if (isFinite(la) && isFinite(lo) && la && lo) body.locationBias = { circle: { center: { latitude: la, longitude: lo }, radius: 50000 } };
        const r = await fetch('https://places.googleapis.com/v1/places:searchText', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Goog-Api-Key': env.GPLACES_KEY,
          'X-Goog-FieldMask': 'places.displayName,places.formattedAddress,places.location,places.nationalPhoneNumber,places.currentOpeningHours.openNow' }, body: JSON.stringify(body) });
        const j = await r.json();
        if (!r.ok) return J({ error: 'google', status: r.status, used: t.used, limit, month: t.month }, 502);
        const places = (j.places || []).map(p => ({ name: (p.displayName && p.displayName.text) || '', addr: p.formattedAddress || '', lat: p.location && p.location.latitude, lon: p.location && p.location.longitude,
          tel: p.nationalPhoneNumber || '', open: p.currentOpeningHours ? !!p.currentOpeningHours.openNow : null }));
        return J({ places, used: t.used, limit, month: t.month });
      } catch (e) { return J({ error: 'google', used: t.used, limit, month: t.month }, 502); }
    }
    // 2026-12-21 総司令「運行予定のレポートで、途中や行き先の近くの人気店・人気スポット・イベントも。到着予想も。上限管理は厳格に、あと何回かも表示」
    //   種類ごとに Google の無料分（月ごと）で止める。問い合わせる前に1回分を数える。返す項目（＝料金の段階）はここで固定し、アプリからは変えられない
    if (u.pathname === '/gapi') {
      const J = (o, st) => new Response(JSON.stringify(o), { status: st || 200, headers: { ...cors, 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
      if (req.method !== 'POST') return J({ error: 'method' }, 405);
      if (!env.GPLACES_KEY || !env.QUOTA) return J({ error: 'nokey' }, 503);
      if (!await ownerOk(req, env)) return J({ error: 'auth' }, 401);
      let a = {}; try { a = (await req.json()) || {}; } catch (e) { }
      const k = String(a.kind || ''), g = GK[k];
      if (!g || k === 'gplace') return J({ error: 'kind' }, 400);
      const body = gBody(k, a);
      if (!body) return J({ error: 'bad' }, 400);
      const limit = glim(env, k), t = await (await env.QUOTA.get(env.QUOTA.idFromName(k)).fetch('https://q/take?limit=' + limit)).json();
      if (!t.ok) return J({ error: 'limit', kind: k, used: t.used, limit, month: t.month }, 429);
      try {
        const r = await fetch(g.url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Goog-Api-Key': env.GPLACES_KEY, 'X-Goog-FieldMask': g.fm }, body: JSON.stringify(body) });
        const j = await r.json();
        if (!r.ok) return J({ error: 'google', status: r.status, kind: k, used: t.used, limit, month: t.month }, 502);
        return J({ kind: k, data: j, used: t.used, limit, month: t.month });
      } catch (e) { return J({ error: 'google', kind: k, used: t.used, limit, month: t.month }, 502); }
    }
    if (u.pathname === '/tle') {
      const g = u.searchParams.get('g') || '';
      if (!['stations', 'weather', 'visual'].includes(g)) {
        return new Response('bad group', { status: 400, headers: { ...cors, 'Content-Type': 'text/plain' } });
      }
      const key = new Request('https://cache.local/tle?g=' + g);
      const cache = caches.default;
      let res = await cache.match(key);
      if (!res) {
        try {
          const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 15000);
          const r = await fetch('https://celestrak.org/NORAD/elements/gp.php?GROUP=' + g + '&FORMAT=tle', { headers: { 'User-Agent': 'cockpit-nav-relay' }, signal: ac.signal }).finally(() => clearTimeout(tm));
          if (!r.ok) throw new Error('upstream ' + r.status);
          const tx = await r.text();
          if (!/^\S.*\n1 /m.test(tx)) throw new Error('not tle');
          res = new Response(tx, { headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'max-age=21600' } });
          ctx.waitUntil(cache.put(key, res.clone()));
        } catch (e) {
          return new Response('upstream', { status: 502, headers: { ...cors, 'Content-Type': 'text/plain' } });
        }
      }
      const out = new Response(res.body, res);
      for (const [k, v] of Object.entries(cors)) out.headers.set(k, v);
      return out;
    }
    if (u.pathname === '/ovp') {
      const q = u.searchParams.get('data') || '';
      if (!/^\[out:json\]/.test(q) || !/traffic_signals|maxheight/.test(q) || q.length > 1500) {
        return new Response(JSON.stringify({ error: 'bad query' }), { status: 400, headers: { ...cors, 'Content-Type': 'application/json' } });
      }
      const key = new Request('https://cache.local/ovp?q=' + encodeURIComponent(q));
      const cache = caches.default;
      let res = await cache.match(key);
      if (!res) {
        const errs = [];
        for (const base of OVP) {
          try {
            const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 25000);
            const r = await fetch(base + '?data=' + encodeURIComponent(q), { headers: { 'User-Agent': 'cockpit-nav-relay' }, signal: ac.signal }).finally(() => clearTimeout(tm));
            if (!r.ok) { errs.push(new URL(base).host + ' ' + r.status); continue; }
            const tx = await r.text();
            if (!/^\s*\{/.test(tx)) { errs.push(new URL(base).host + ' not json'); continue; }
            const j = JSON.parse(tx);
            if (j.remark && /error|timed out|timeout/i.test(j.remark)) { errs.push(new URL(base).host + ' remark'); continue; }
            res = new Response(JSON.stringify({ src: new URL(base).host, elements: j.elements || [] }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=43200' } });
            ctx.waitUntil(cache.put(key, res.clone()));
            break;
          } catch (e) { errs.push(new URL(base).host + ' ' + (e && e.name || 'error')); }
        }
        if (!res) return new Response(JSON.stringify({ error: 'upstream', detail: errs.join(', ') }), { status: 502, headers: { ...cors, 'Content-Type': 'application/json' } });
      }
      const out = new Response(res.body, res);
      for (const [k, v] of Object.entries(cors)) out.headers.set(k, v);
      return out;
    }
    const lat = Number(u.searchParams.get('lat')), lon = Number(u.searchParams.get('lon'));
    const nm = Math.min(250, Math.max(5, Number(u.searchParams.get('nm')) || 25));
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
      return new Response('lat と lon を指定してください', { status: 400, headers: cors });
    }
    const la = lat.toFixed(2), lo = lon.toFixed(2);
    const key = new Request(`https://cache.local/ac/${la}/${lo}/${nm}`);
    const cache = caches.default;
    let res = await cache.match(key);
    if (!res) {
      // 2026-12-16 取得先が止まっても続くよう adsb.fi・adsb.one も足す（どれも readsb 形式。adsb.fi は aircraft に入る）
      const srcs = [`https://api.adsb.lol/v2/point/${la}/${lo}/${nm}`, `https://api.airplanes.live/v2/point/${la}/${lo}/${nm}`, `https://opendata.adsb.fi/api/v2/lat/${la}/lon/${lo}/dist/${nm}`, `https://api.adsb.one/v2/point/${la}/${lo}/${nm}`];
      const lastKey = new Request(`https://cache.local/aclast/${(+la).toFixed(1)}/${(+lo).toFixed(1)}`);
      let empty = null;
      for (const s of srcs) {
        try {
          const r = await fetch(s, { headers: { 'User-Agent': 'cockpit-nav-relay' }, signal: AbortSignal.timeout(7000) });
          if (!r.ok) continue;
          const j = await r.json();
          const ac = j.ac || j.aircraft || [];
          // 2026-12-16 取得先が0機を返すことがあるので、0機なら次の取得先も試す（0機はキャッシュしない）
          if (!ac.length && s !== srcs[srcs.length - 1]) { empty = empty || s; continue; }
          res = new Response(JSON.stringify({ src: new URL(s).host, ac }), {
            headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=10' },
          });
          if (ac.length) { ctx.waitUntil(cache.put(key, res.clone())); ctx.waitUntil(cache.put(lastKey, new Response(JSON.stringify({ src: new URL(s).host + '（前回）', ac, t: Date.now() }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=600' } }))); }
          break;
        } catch (e) { /* 次の取得先へ */ }
      }
      // 全部の取得先が止まった・0機のときは、10分以内の前回の答えを返す（無ければ0機／エラー）
      if (!res) { const last = await cache.match(lastKey); if (last) res = last; }
      if (!res && empty) res = new Response(JSON.stringify({ src: new URL(empty).host, ac: [] }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=10' } });
      if (!res) return new Response(JSON.stringify({ error: 'upstream' }), { status: 502, headers: { ...cors, 'Content-Type': 'application/json' } });
    }
    const out = new Response(res.body, res);
    for (const [k, v] of Object.entries(cors)) out.headers.set(k, v);
    return out;
  },
};

// 2026-12-21 Google の検索回数を月ごとに数える（1か所で数えるので、3台の iPhone から使っても合計で上限を守る）
// Google の種類ごと：無料分（月）・問い合わせ先・返す項目
const PF = 'places.displayName,places.formattedAddress,places.location,places.primaryTypeDisplayName';
const GK = {
  gplace: { free: 1000 },   // 場所の検索（電話番号・営業中まで＝Enterprise）
  groute: { free: 5000, url: 'https://routes.googleapis.com/directions/v2:computeRoutes', fm: 'routes.duration,routes.staticDuration,routes.distanceMeters,routes.polyline.encodedPolyline' },   // 渋滞を考えた道順（Pro）
  gnear: { free: 5000, url: 'https://places.googleapis.com/v1/places:searchNearby', fm: PF },   // 近くの人気の場所（Pro）
  gtext: { free: 5000, url: 'https://places.googleapis.com/v1/places:searchText', fm: PF },   // イベント会場・途中のスポット（Pro）
};
const glim = (env, k) => Math.max(0, Math.min(GK[k].free, +(env['LIMIT_' + k.toUpperCase()] || (k === 'gplace' ? env.GPLACES_LIMIT : 0) || GK[k].free)));
const ll = p => Array.isArray(p) && isFinite(p[0]) && isFinite(p[1]) && Math.abs(p[0]) <= 90 && Math.abs(p[1]) <= 180 ? { latitude: +(+p[0]).toFixed(3), longitude: +(+p[1]).toFixed(3) } : null;
const NEAR = { food: ['restaurant', 'cafe'], spot: ['tourist_attraction', 'park', 'museum', 'shopping_mall'] };
function gBody(k, a) {
  if (k === 'groute') {
    const o = ll(a.o), d = ll(a.d); if (!o || !d) return null;
    return { origin: { location: { latLng: o } }, destination: { location: { latLng: d } }, travelMode: 'DRIVE', routingPreference: 'TRAFFIC_AWARE', languageCode: 'ja', regionCode: 'JP' };
  }
  if (k === 'gnear') {
    const c = ll(a.c), ty = NEAR[a.t]; if (!c || !ty) return null;
    return { includedTypes: ty, maxResultCount: 6, rankPreference: 'POPULARITY', languageCode: 'ja', regionCode: 'JP', locationRestriction: { circle: { center: c, radius: 1500 } } };
  }
  if (k === 'gtext') {
    const q = String(a.q || '').trim().slice(0, 40); if (!q) return null;
    const b = { textQuery: q, languageCode: 'ja', regionCode: 'JP', pageSize: 6 };
    const poly = String(a.poly || '');
    if (poly) { if (poly.length > 20000) return null; b.searchAlongRouteParameters = { polyline: { encodedPolyline: poly } }; }
    else { const c = ll(a.c); if (!c) return null; b.locationBias = { circle: { center: c, radius: 5000 } }; }
    return b;
  }
  return null;
}

async function sha(t) { return new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t))); }
function same(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; }
async function ownerTok(env) {
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.COCKPIT_PASS), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return [...new Uint8Array(await crypto.subtle.sign('HMAC', k, new TextEncoder().encode('cockpit-owner-v1')))].map(b => b.toString(16).padStart(2, '0')).join('');
}
async function ownerOk(req, env) {
  if (!env.COCKPIT_PASS) return true;
  const t = String(req.headers.get('X-CN-Token') || '');
  return t.length === 64 && same(await sha(t), await sha(await ownerTok(env)));
}

export class Quota {
  constructor(state) { this.state = state; }
  async fetch(req) {
    const u = new URL(req.url), limit = +(u.searchParams.get('limit') || 1000);
    const now = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/Los_Angeles' }));
    const month = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + (u.searchParams.get('per') === 'hour' ? 'T' + String(now.getDate()).padStart(2, '0') + String(now.getHours()).padStart(2, '0') : '');
    let c = (await this.state.storage.get('c')) || { month, used: 0 };
    if (c.month !== month) c = { month, used: 0 };
    if (u.pathname === '/take') {
      if (c.used >= limit) return Response.json({ ok: false, used: c.used, limit, month });
      c.used++; await this.state.storage.put('c', c);
      return Response.json({ ok: true, used: c.used, limit, month });
    }
    return Response.json({ used: c.used, limit, month });
  }
}
