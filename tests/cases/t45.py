import os,re
# 回帰（第049号）：本番配備（pages.yml）の実行環境が自動検査（qa.yml）とそろっていること。部品の取り込みに失敗したらすぐ止まること
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Q=open(root+'/.github/workflows/qa.yml',encoding='utf-8').read();P=open(root+'/.github/workflows/pages.yml',encoding='utf-8').read()
def ver(s,k):return re.findall(k+r":\s*'?([0-9.]+)'?",s)
def pw(s):return re.findall(r'playwright==([0-9.]+)',s)
for k in('python-version','node-version'):
  q,p=ver(Q,k),ver(P,k);print(k,'qa',q,'pages',p);print(('OK ' if q and p and set(q)==set(p) else 'NG ')+k)
q,p=pw(Q),pw(P);print('playwright qa',q,'pages',p);print('OK playwright' if q and p and set(q)==set(p) else 'NG playwright')
# 取り込みを && でつなぐと、set -e でも失敗が見過ごされる
bad=[l.strip() for l in (Q+P).splitlines() if re.search(r'(pip install|playwright install)[^\n]*&&',l)]
print('OK noChain' if not bad else 'NG chain '+str(bad))
# 取り込みをする run には set -euo pipefail がある
def blocks(s):return re.findall(r'run: \|\n((?:[ ]{10}.*\n?)+)',s)
miss=[b.split('\n')[0] for b in blocks(Q)+blocks(P) if 'install' in b and 'set -euo pipefail' not in b]
print('OK stopOnFail' if not miss else 'NG stopOnFail '+str(miss))
# 実行する機械の版も同じで、ubuntu-latest（勝手に変わる）を使わない（第052号：26.04 で WebKit の部品が入らなかった）
ro=lambda t:re.findall(r'runs-on:\s*([\w.-]+)',t)
print('runs-on qa',ro(Q),'pages',ro(P));print('OK runner' if ro(Q) and set(ro(Q))==set(ro(P)) and not any('latest' in x for x in ro(Q)+ro(P)) else 'NG runner')
# 起動試験は開始ボタンを画面の中で直接押す（第050号：本番では開始画面がはみ出してマウスで押せず止まった）
S=open(root+'/scripts/smoke_site.py',encoding='utf-8').read()
print('OK smokeClick' if "pg.click('#go')" not in S and "getElementById('go').click()" in S else 'NG smokeClick')
# 起動試験・画面操作性の試験は、OneDrive の自動サインインでログイン画面へ移らないようにしてから開く（2026-11-30：配備前の起動試験が Microsoft のログイン画面に移って止まった）
X=open(root+'/scripts/ux_site.py',encoding='utf-8').read()
ok=lambda t:t.find("localStorage.setItem('odTry'")!=-1 and t.find("localStorage.setItem('odTry'")<t.find('pg.goto(')
print('OK noAutoSignin' if ok(S) and ok(X) else 'NG noAutoSignin')
# pipefail のもとで echo "$大きな変数" | grep -q を使わない（grep が先に終わると echo が SIGPIPE で失敗し、一致しても不一致になる。2026-11-30 公開ページの受入検査が毎回失敗した原因）
bad=[l.strip()[:60] for l in P.split('\n') if re.search(r'echo\s+"\$\w+"\s*\|\s*grep\s+-\w*q',l) and not l.strip().startswith('#')]
print('OK noEchoGrepQ' if not bad else 'NG noEchoGrepQ '+str(bad))
print('ERR []')
