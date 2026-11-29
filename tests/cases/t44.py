import os,subprocess,sys,threading,http.server,functools,tempfile
# 本番用の成果物（検査用の窓口を除いたもの）を組み立てて、実際に起動できるか（第048号）。pages.yml と同じスクリプトを使う
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out=tempfile.mkdtemp()+'/_site'
r=subprocess.run(['bash','scripts/build_site.sh','0123456789abcdef0123456789abcdef01234567',out],cwd=root,capture_output=True,text=True)
print(r.stdout[-400:],r.stderr[-400:]);print('OK build' if r.returncode==0 else 'NG build')
if r.returncode==0:
  srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=out));threading.Thread(target=srv.serve_forever,daemon=True).start()
  env=dict(os.environ,SMOKE_LEAFLET=os.environ['QA_NM']+'/leaflet/dist/leaflet.js',SMOKE_CHROME=os.environ.get('QA_CHROME') or '')
  if not env['SMOKE_CHROME']:env.pop('SMOKE_CHROME')
  s=subprocess.run([sys.executable,'scripts/smoke_site.py',f'http://127.0.0.1:{srv.server_address[1]}/'],cwd=root,capture_output=True,text=True,env=env,timeout=120)
  print(s.stdout[-400:],s.stderr[-300:]);print('OK smoke' if s.returncode==0 else 'NG smoke')
print('ERR []')
