import sqlite3,json,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
root=Path(__file__).resolve().parent
db=sqlite3.connect(root/'demo.sqlite')
db.execute("CREATE TABLE IF NOT EXISTS revision(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, saved TEXT DEFAULT CURRENT_TIMESTAMP)")
url='http://127.0.0.1:8765'
class Handler(BaseHTTPRequestHandler):
 def reply(self,body,status=200,mime='application/json'):
  self.send_response(status)
  self.send_header('Content-Type',mime+'; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Frame-Options','DENY')
  self.end_headers()
  self.wfile.write(body.encode())
 def do_GET(self):
  if self.headers.get('Host')!=url[7:]:return self.send_error(403)
  if self.path=='/':return self.reply((root/'SunHouse_QuanLyNoiBo.html').read_text(encoding='utf8'),200,'text/html')
  if self.path!='/state':return self.send_error(404)
  r=db.execute('SELECT id,payload FROM revision ORDER BY id DESC LIMIT 1').fetchone()
  self.reply(json.dumps(r or [0,None]))
 def do_POST(self):
  if self.path!='/state' or self.headers.get('Origin')!=url or self.headers.get('Host')!=url[7:]:return self.send_error(403)
  try:
   n=int(self.headers['Content-Length'])
   if not 0<n<=8000000:raise ValueError()
   rev,payload=json.loads(self.rfile.read(n))
   obj=json.loads(payload)
   for k in 'products users invoices payments exports customers receipts counts warranties checks audit'.split():
    if not isinstance(obj[k],list):raise ValueError()
   if not any(u['role']=='manager' and u['active'] for u in obj['users']):raise ValueError()
   if any(p['stock']<0 for p in obj['products']):raise ValueError()
   with db:
    db.execute('BEGIN IMMEDIATE')
    if db.execute('SELECT coalesce(max(id),0) FROM revision').fetchone()[0]!=rev:return self.reply('null',409)
    new=db.execute('INSERT INTO revision(payload) VALUES(?)',(payload,)).lastrowid
    db.execute('DELETE FROM revision WHERE id<=?',(new-30,))
   self.reply(str(new))
  except (ValueError,KeyError,TypeError,sqlite3.Error):self.reply('null',400)
if __name__=='__main__':
 server=HTTPServer(('127.0.0.1',8765),Handler)
 print(url,flush=True)
 webbrowser.open(url)
 server.serve_forever()
