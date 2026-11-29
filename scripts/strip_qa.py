#!/usr/bin/env python3
"""本番配備用：index.html から自動検査専用の窓口（/*QA:BEGIN*/ … /*QA:END*/）を取り除く。
使い方：python3 scripts/strip_qa.py index.html 出力先.html [コミットSHA]"""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
n = len(re.findall(r'/\*QA:BEGIN\*/', s))
if n == 0 or n != len(re.findall(r'/\*QA:END\*/', s)): sys.exit('QA の印が見つからない・対になっていない')
s = re.sub(r'/\*QA:BEGIN\*/[\s\S]*?/\*QA:END\*/', '', s)
for w in ('window.__qa', 'window.__odTest'):
    if w in s: sys.exit(w + ' が残っている')
if len(sys.argv) > 3 and re.fullmatch(r'[0-9a-f]{7,40}', sys.argv[3]):
    s, k = re.subn(r"COMMIT=''", "COMMIT='%s'" % sys.argv[3], s, count=1)
    if not k: sys.exit("COMMIT='' が見つからない")
open(dst, 'w', encoding='utf-8').write(s)
print('取り除いた', n, 'か所 →', dst)
