// Cockpit Nav 航空機データ中継（Cloudflare Workers）
// adsb.lol / airplanes.live の公開航空機位置を、ブラウザのアプリに渡す（10秒キャッシュ）
// /delay で鉄道の遅延情報も中継する
// /ovp で信号と規制（OpenStreetMap の Overpass）を中継する（12時間キャッシュ。信号・規制の問い合わせだけ受け付ける）
const OVP = ['https://overpass-api.de/api/interpreter', 'https://overpass.osm.jp/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter'];
const ORIGIN = '*';
export default {
  async fetch(req, env, ctx) {
    const cors = { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Methods': 'GET, OPTIONS', 'Vary': 'Origin' };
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
