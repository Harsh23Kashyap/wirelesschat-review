"""Explicit one-run authenticated cached-route validation, no generation."""
import sys,json,threading,hashlib
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
p=json.load(open('/tmp/wireless-session-private.json'));token=p['token']
if not token:raise RuntimeError('Authenticated session not ready')
server.store.session(hashlib.sha256(token.encode()).hexdigest(),p['email'])
http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
body={'question':'Explain subband full duplex','sources':['arxiv','tdocs','tstr'],'temporary':True}
try:
 req=Request('http://127.0.0.1:'+str(http.server_port)+'/api/ask',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
 with urlopen(req,timeout=55) as r:out=json.load(r)
 json.dump(out,open('/tmp/wireless-new-server-cached-result.json','w'))
 print({'result_present':bool(out.get('result')),'keys':list(out),'lanes':list(out.get('result',{}).get('outputs',{})),'no_archive':out.get('chat') is None})
except HTTPError as e:
 print({'status':e.code,'error_body':e.read().decode()})
finally:http.shutdown();http.server_close()
