from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import json,secrets,threading,unicodedata,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
rooms={}; lock=threading.Lock()
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',s.upper().replace('Ñ','\ue000')) if not unicodedata.combining(c)).replace('\ue000','Ñ')
class Handler(SimpleHTTPRequestHandler):
 def do_POST(self):
  try:
   d=json.loads(self.rfile.read(int(self.headers['Content-Length']))); a=d['action']
   with lock:
    if a=='create':
     key=secrets.token_hex(16); r={'admin':key,'groups':[{'code':secrets.token_hex(4).upper(),'players':{},'letters':[]} for _ in range(max(2,min(10,int(d['groups']))))],'cap':max(2,min(30,int(d['cap']))),'max':max(6,min(10,int(d['max']))),'word':'','hint':'','status':'waiting','winner':None}; rooms[key]=r; out={'token':key}
    elif a=='join':
     r,g=next((r,g) for r in rooms.values() for g in r['groups'] if g['code']==d['code'].upper().strip()); assert len(g['players'])<r['cap'],'Sala llena'; t=secrets.token_hex(16); g['players'][t]=d['name'][:40]; out={'token':t}
    else:
     t=d['token']; r=next(r for r in rooms.values() if r['admin']==t or any(t in g['players'] for g in r['groups'])); admin=t==r['admin']; idx=next((i for i,g in enumerate(r['groups']) if t in g['players']),None)
     if a=='start':
      assert admin; w=norm(d['word'].strip()); assert w and any(c.isalpha() for c in w),'Palabra inválida'; r.update(word=w,hint=d.get('hint',''),status='playing',winner=None); [g.update(letters=[]) for g in r['groups']]
     if a=='guess':
      assert idx is not None and r['status']=='playing','Ronda finalizada'; g=r['groups'][idx]; l=d['letter']; assert l in 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ' and len(l)==1; assert sum(c not in r['word'] for c in g['letters'])<r['max'],'Sin intentos';
      if l not in g['letters']: g['letters'].append(l)
      if all(not c.isalpha() or c in g['letters'] for c in r['word']): r.update(status='finished',winner=idx)
      elif all(sum(c not in r['word'] for c in g['letters'])>=r['max'] for g in r['groups']): r['status']='finished'
     out={'admin':admin,'idx':idx,'status':r['status'],'winner':r['winner'],'hint':r['hint'],'max':r['max'],'groups':[{'code':g['code'] if admin else None,'names':list(g['players'].values()),'letters':g['letters'],'errors':sum(c not in r['word'] for c in g['letters']),'mask':''.join(c if not c.isalpha() or c in g['letters'] or r['status']=='finished' else '_' for c in r['word'])} for g in r['groups']]}
   self.send_response(200)
  except Exception as e:
   out={'error':str(e) or 'Código o sesión inválida'}; self.send_response(400)
  self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(json.dumps(out).encode())
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',8000))),Handler).serve_forever()
