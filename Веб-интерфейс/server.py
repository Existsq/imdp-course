import os,subprocess,tempfile,sys,json,gzip,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.request import urlopen
root=Path(__file__).resolve().parent
url='http://127.0.0.1:8764'
class Handler(BaseHTTPRequestHandler):
 def send_data(self,b,typ='text/plain',code=200,compress=False):
  self.send_response(code)
  self.send_header('Content-Type',typ+'; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  if compress:
   b=gzip.compress(b,compresslevel=1)
   self.send_header('Content-Encoding','gzip')
  self.send_header('Content-Length',str(len(b)))
  self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/status':return self.send_data(b'SimVitro-v3')
  if self.path!='/':return self.send_error(404)
  self.send_data((root/'live.html').read_bytes(),'text/html')
 def do_POST(self):
  if self.path!='/run' or self.headers.get('Host')!='127.0.0.1:8764' or self.headers.get('Origin')!=url or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
  try:
   n=int(self.headers['Content-Length'])
   if not 0<n<=256:raise ValueError
   v=json.loads(self.rfile.read(n))
   if type(v)!=list or len(v)!=8 or any(type(x)!=int or not 1<=x<=cap for x,cap in zip(v,[3]*5+[48,200,2])):raise ValueError
  except (TypeError,ValueError):return self.send_error(400)
  try:
   def simulate(i):
    return subprocess.check_output([exe,''.join(map(str,v[:5])),str(v[5]),str(v[6]/v[7]),str(1100400+i*1000)],timeout=25)
   from concurrent.futures import ThreadPoolExecutor
   with ThreadPoolExecutor(max_workers=2) as pool:
    data=b'['+b','.join(pool.map(simulate,range(v[7])))+b']'
   self.send_data(data,'application/json',compress=True)
  except subprocess.SubprocessError:self.send_error(500)
def show():
 if '--open' in sys.argv:webbrowser.get('open -a Dia %s').open(url)
try:server=HTTPServer(('127.0.0.1',8764),Handler)
except OSError:
 if urlopen(url+'/status',timeout=3).read()==b'SimVitro-v3':show();sys.exit()
 raise
with tempfile.TemporaryDirectory() as temp:
 exe=Path(temp)/'sim'
 s=(root.parent/'Электронное приложение'/'medlab.cpp').read_text()
 (Path(temp)/'core.hpp').write_text(s[:s.index('int main(')])
 subprocess.run(['c++','-std=c++17','-O3','-I',temp,root/'simulate.cpp','-o',exe],check=True)
 print('SimVitro',url,' · Оставьте это окно открытым. Для остановки нажмите Ctrl+C.',flush=True)
 show()
 try:server.serve_forever()
 except KeyboardInterrupt:pass
