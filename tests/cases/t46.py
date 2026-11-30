import os,subprocess,sys,threading,http.server,functools,tempfile
# 画面操作性（第052号）：本番用の成果物で、SYSTEM START を人と同じ方法（画面の座標を押す・必要ならスクロール）で押せるか
# 4つの画面の大きさ × ウェブフォントが届かない／届いた（幅の広い文字で代用）。CI では WebKit でも試す。失敗したら写真と位置を QA_OUT/ux に保存
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out=tempfile.mkdtemp()+'/_site'
r=subprocess.run(['bash','scripts/build_site.sh','0123456789abcdef0123456789abcdef01234567',out],cwd=root,capture_output=True,text=True)
print('OK build' if r.returncode==0 else 'NG build '+r.stderr[-300:])
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=out));srv.RequestHandlerClass.log_message=lambda *a:None
threading.Thread(target=srv.serve_forever,daemon=True).start()
env=dict(os.environ,SMOKE_LEAFLET=os.environ['QA_NM']+'/leaflet/dist/leaflet.js')
if os.environ.get('QA_CHROME'):env['SMOKE_CHROME']=os.environ['QA_CHROME']
brs='chromium,webkit' if os.environ.get('QA_WEBKIT')=='1' else 'chromium'
s=subprocess.run([sys.executable,'scripts/ux_site.py',f'http://127.0.0.1:{srv.server_address[1]}/',os.path.join(os.environ.get('QA_OUT','/tmp/qa-shots'),'ux'),'--fonts','block,wide','--browser',brs],cwd=root,capture_output=True,text=True,env=env,timeout=400)
print(s.stdout[-1500:],s.stderr[-400:]);print('browsers',brs)
print('OK ux' if s.returncode==0 else 'NG ux')
print('ERR []')
