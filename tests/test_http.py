import unittest,tempfile,threading,json,sys,hashlib
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from core import Store
class HttpTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();server.store=Store(self.tmp.name+'/db');server.memory=server.Memory(server.store);self.calls=[]
  self.original=server.remote
  def mock(path,token=None,body=None):
   self.calls.append((path,body));return {'outputs':{'arxiv':{'end_output':'Synthetic prior answer','citations':[]}}}
  server.remote=mock;server.store.session(hashlib.sha256(b'fixture').hexdigest(),'tester')
  self.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
  self.thread=threading.Thread(target=self.http.serve_forever);self.thread.start()
 def tearDown(self):
  self.http.shutdown();self.thread.join();self.http.server_close();server.remote=self.original;self.tmp.cleanup()
 def api(self,path,body=None,token='fixture'):
  r=Request('http://127.0.0.1:'+str(self.http.server_port)+path,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
  try:
   with urlopen(r) as res:return res.status,json.load(res)
  except HTTPError as e:return e.code,json.load(e)
 def test_multiturn_context_sent_upstream(self):
  status,a=self.api('/api/ask',{'question':'Explain SBFD','sources':['arxiv']});self.assertEqual(status,200)
  status,b=self.api('/api/ask',{'question':'Discuss latency','sources':['arxiv'],'chat':a['chat']});self.assertEqual(status,200)
  from urllib.parse import unquote
  sent=unquote(self.calls[-1][0]);self.assertIn('Explain+SBFD',sent);self.assertIn('Discuss+latency',sent)
 def test_temporary_context_and_no_archive(self):
  status,a=self.api('/api/ask',{'question':'latency','sources':['arxiv'],'temporary':True,'context':[{'question':'SBFD','result':{'end_output':'prior'}}]})
  self.assertEqual(status,200);self.assertIsNone(a['chat']);self.assertEqual(self.api('/api/archive')[1],[]);self.assertIn('SBFD',self.calls[-1][0])
 def test_attachment_skips_cache(self):
  status,a=self.api('/api/ask',{'question':'Summarize this paper','sources':['arxiv'],'attachment':{'name':'paper.pdf','text':'DOCTEXT'}})
  self.assertEqual(status,200);self.assertFalse(any(c[0].startswith('/db_get/') for c in self.calls[:1]))
 def test_similar_route(self):
  server.remote=lambda path,token=None,body=None:[['1','Other question'],['2','Same question']]
  status,a=self.api('/api/similar',{'question':'Same question','sources':['arxiv']});self.assertEqual(status,200);self.assertEqual(a['similar'],['Other question'])
 def test_followup_uses_standalone_question_for_cache(self):
  _,a=self.api('/api/ask',{'question':'What is massive MIMO?','sources':['arxiv']})
  _,b=self.api('/api/ask',{'question':'what about uplink?','sources':['arxiv'],'chat':a['chat']})
  self.assertIn('massive',self.calls[-1][0].lower());self.assertIn('uplink',self.calls[-1][0]);self.assertIn('massive MIMO',b['searched_for'])
 def test_invalid_owner(self):self.assertEqual(self.api('/api/archive',token='wrong')[0],403)
 def test_delete_restore(self):
  _,a=self.api('/api/ask',{'question':'Q','sources':['arxiv']});c=a['chat']
  self.assertEqual(self.api('/api/delete',{'chat':c})[0],200);self.assertEqual(self.api('/api/archive')[1],[])
  self.assertEqual(self.api('/api/restore',{'chat':c})[0],200);self.assertEqual(len(self.api('/api/archive')[1]),1)
 def test_no_source(self):self.assertEqual(self.api('/api/ask',{'question':'Q','sources':[]})[0],400)
 def test_restrict_auth(self):self.assertEqual(self.api('/api/auth/send-otp',{'email':'other@example.test'})[0],403);self.assertEqual(self.calls,[])
 def test_idempotent_concurrent_saved_answer(self):
  import time,concurrent.futures
  calls=[]
  def slow(path,token=None,body=None):
   calls.append(path);time.sleep(.15);return {'outputs':{'arxiv':{'end_output':'Fixture only'}}}
  server.remote=slow
  body={'question':'One submission','sources':['arxiv'],'idempotency_key':'same-key'}
  with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:self.api('/api/ask',body),range(2)))
  self.assertEqual(len(calls),1);self.assertEqual(len(server.store.list('tester')),1)
  status,replayed=self.api('/api/ask',body);self.assertEqual(status,200)
  self.assertEqual(replayed,next(data for status,data in results if status==200));self.assertEqual(len(calls),1)
  self.assertEqual(self.api('/api/ask',{**body,'question':'Changed'})[0],400)
 def test_background_requires_key(self):
  self.assertEqual(self.api('/api/ask',{'question':'Q','sources':['arxiv'],'background':True})[0],400)

 def test_reopened_saved_context_is_durable_and_owner_scoped(self):
  _,a=self.api('/api/ask',{'question':'Original topic','sources':['arxiv']})
  self.api('/api/ask',{'question':'What about that method?','sources':['arxiv'],'chat':a['chat']})
  self.assertIn('Original+topic',self.calls[-1][0])
  self.assertEqual(self.api('/api/turns?chat='+a['chat'],token='wrong')[0],403)
 def test_temporary_does_not_read_saved_history_or_profile(self):
  server.store.profile('tester',{'notes':'PRIVATE PROFILE SENTINEL'})
  _,a=self.api('/api/ask',{'question':'PRIVATE SAVED SENTINEL','sources':['arxiv']})
  self.api('/api/ask',{'question':'Temporary followup','sources':['arxiv'],'temporary':True,'chat':a['chat'],'use_profile':True,'context':[{'question':'Temporary topic','result':{'end_output':'Temporary answer method'}}]})
  sent=self.calls[-1][0]
  self.assertNotIn('PRIVATE',sent);self.assertIn('Temporary+topic',sent)
 def test_deleted_turn_absent_from_context(self):
  _,a=self.api('/api/ask',{'question':'Removed topic sentinel','sources':['arxiv']})
  self.api('/api/delete-turn',{'chat':a['chat'],'turn':a['turn']})
  self.api('/api/ask',{'question':'Different topic','sources':['arxiv'],'chat':a['chat']})
  self.assertNotIn('Removed+topic+sentinel',self.calls[-1][0])
 def test_acronym_preflight_uses_saved_full_form(self):
  def mock(path,token=None,body=None):
   self.calls.append((path,body))
   return {'acronyms':[{'acronym':'MIMO','definition':['wrong meaning']},{'acronym':'OFDM','definition':['Orthogonal frequency division multiplexing']}]} if path.startswith('/detect_acronyms') else {'outputs':{'arxiv':{'end_output':'Known topic'}}}
  server.remote=mock
  _,a=self.api('/api/ask',{'question':'Explain MIMO (multiple-input multiple-output)','sources':['arxiv']})
  status,data=self.api('/api/acronyms',{'question':'Compare MIMO and OFDM','chat':a['chat']})
  self.assertEqual(status,200);self.assertIn('MIMO (multiple-input multiple-output)',data['resolved_question']);self.assertEqual([x['acronym'] for x in data['acronyms']],['OFDM'])
  self.assertIn('multiple-input multiple-output',self.calls[-1][1]['question'])
 def test_acronym_preflight_temporary_isolation(self):
  server.remote=lambda *args,**kwargs:{'acronyms':[{'acronym':'ABC','definition':['unresolved']}]}
  status,data=self.api('/api/acronyms',{'question':'ABC','temporary':True,'context':[{'question':'ABC (alpha beta choice)','result':{}}]})
  self.assertEqual(status,200);self.assertEqual(data['resolved_question'],'ABC (alpha beta choice)');self.assertEqual(data['acronyms'],[])
 def test_acronym_saved_context_wrong_owner(self):
  _,a=self.api('/api/ask',{'question':'Private topic','sources':['arxiv']})
  server.store.session(hashlib.sha256(b'other').hexdigest(),'other')
  status,_=self.api('/api/acronyms',{'question':'MIMO','chat':a['chat']},token='other')
  self.assertIn(status,(400,403,404))
