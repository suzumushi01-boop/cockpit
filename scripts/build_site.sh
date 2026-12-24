#!/usr/bin/env bash
# 本番用の成果物を組み立てる：検査用の窓口を除き、コミットを埋め込み、必要なファイルをそろえて確かめる
# 使い方：bash scripts/build_site.sh <コミットSHA> <出力先>（自動検査 t44 と本番配備 pages.yml の両方で使う）
set -euo pipefail
SHA="$1"; OUT="$2"
rm -rf "$OUT"; mkdir -p "$OUT"
python3 scripts/strip_qa.py index.html "$OUT/index.html" "$SHA"
for f in manifest.webmanifest icon-192.png icon-512.png soramame.json tile-sw.js; do
  [ -s "$f" ] || { echo "::error::配備に必要なファイル $f がない"; exit 1; }
  cp "$f" "$OUT/"
done
if grep -Eq "window\.__qa|window\.__odTest|QA:BEGIN|QA:END" "$OUT/index.html"; then echo "::error::検査用の窓口が残っている"; exit 1; fi
grep -q "COMMIT='$SHA'" "$OUT/index.html" || { echo "::error::コミットが埋め込まれていない"; exit 1; }
python3 - "$OUT/index.html" <<'PY'
import re,subprocess,sys,tempfile
s=open(sys.argv[1],encoding='utf-8').read()
js='\n'.join(re.findall(r'<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>',s))
f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8');f.write(js);f.close()
r=subprocess.run(['node','--check',f.name]);sys.exit(r.returncode)
PY
echo "組み立て完了：$OUT（$(ls "$OUT" | tr '\n' ' ')）"
