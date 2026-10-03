import unittest,tempfile,threading,hashlib,json,base64,time,sys
from pathlib import Path
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import server
from core import Store
class DocumentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=server.store;self.remote=server.remote;self.gen=server.generate;server.store=Store(self.tmp.name+'/db.sqlite');server.store.session(hashlib.sha256(b'fixture').hexdigest(),'tester');self.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=self.http.serve_forever,daemon=True).start();self.base='http://127.0.0.1:'+str(self.http.server_port)
 def tearDown(self):self.http.shutdown();server.store=self.old;server.remote=self.remote;server.generate=self.gen;self.tmp.cleanup()
 def post(self,path,p):return json.load(urlopen(Request(self.base+path,data=json.dumps(p).encode(),headers={'Authorization':'Bearer fixture','Content-Type':'application/json'})))
 def test_text_csv(self):
  for name,text in [('doc.txt','Wireless content'),('doc.csv','A,B\n8,16')]:
   d=self.post('/api/attachment',{'name':name,'data':base64.b64encode(text.encode()).decode()});self.assertEqual(d['text'],text)
 def test_pdf_table_and_extract(self):
  i=server.store.create('tester','Topic');server.store.append('tester',i,'Question',{'outputs':{'arxiv':{'end_output':'| System | Antennas |\n|---|---|\n| A | 8 |'}}})
  d=self.post('/api/pdf',{'chat':i});b=base64.b64decode(d['data']);self.assertTrue(b.startswith(b'%PDF'));d=self.post('/api/attachment',{'name':'answer.pdf','data':base64.b64encode(b).decode()});self.assertIn('Antennas',d['text']);self.assertIn('Page 1',d['text'])
 def test_background_generation(self):
  import os
  before=os.environ.get('GENERATION_ENABLED');os.environ['GENERATION_ENABLED']='true';server.remote=lambda *a,**k:[];server.generate=lambda *a,**k:{'outputs':{'arxiv':{'end_output':'Synthetic test answer'}}}
  try:
   d=self.post('/api/ask',{'question':'Question','sources':['arxiv'],'temporary':True,'background':True,'idempotency_key':'fixture-background'});
   for _ in range(20):
    j=server.store.job('tester',d['job'])
    if j['state']=='complete':break
    time.sleep(.02)
   self.assertEqual(j['data']['result']['outputs']['arxiv']['end_output'],'Synthetic test answer')
  finally:
   if before is None:os.environ.pop('GENERATION_ENABLED',None)
   else:os.environ['GENERATION_ENABLED']=before
