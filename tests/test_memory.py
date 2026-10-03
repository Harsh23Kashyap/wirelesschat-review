import unittest,tempfile,os,json
os.environ.pop('OPENAI_API_KEY',None)
from core import Store
from memory import Memory,refs_of,extractive_gist
def result(ans,cits):return {'outputs':{'arxiv':{'end_output':ans,'citations_obj':{'[%d]'%(i+1):{'title':t,'url':'https://arxiv.org/abs/%d'%i} for i,t in enumerate(cits)}}}}
class T(unittest.TestCase):
 def setUp(self):
  self.f=tempfile.mktemp(suffix='.sqlite');self.store=Store(self.f);self.m=Memory(self.store)
 def tearDown(self):os.path.exists(self.f) and os.remove(self.f)
 def turn(self,chat,q,sa,ans,cits,owner='o'):
  self.store.append(owner,chat,q,result(ans,cits));t=self.store.turns(owner,chat)[-1]
  self.m.after_turn(owner,chat,t['id'],q,sa,t['result'],background=False)
 def test_followup_rewrite_carries_topic(self):
  chat=self.store.create('o','t');self.turn(chat,'What is massive MIMO?','What is massive MIMO?','Massive MIMO uses many antennas [1].',['Massive MIMO survey','Other'])
  s,g,_=self.m.load('o',chat);r=self.m.standalone('what about uplink?',s,g)
  self.assertIn('massive MIMO',r['question']);self.assertIn('uplink',r['question']);self.assertEqual(r['how'],'rule')
 def test_citation_resolves_to_paper(self):
  chat=self.store.create('o','t');self.turn(chat,'q','q','a [1] [2]',['Paper One','Paper Two'])
  s,g,_=self.m.load('o',chat);r=self.m.standalone('explain citation 2 in more detail',s,g)
  self.assertIn('Paper Two',r['question']);self.assertEqual(r['resolved'][0]['n'],2)
  r=self.m.standalone('what does [1] say about latency?',s,g);self.assertIn('Paper One',r['question'])
  r=self.m.standalone('the second paper please',s,g);self.assertIn('Paper Two',r['question'])
 def test_missing_citation_asks(self):
  chat=self.store.create('o','t');self.turn(chat,'q','q','a',['Only'])
  s,g,_=self.m.load('o',chat);r=self.m.standalone('explain citation 9',s,g);self.assertEqual(r['how'],'missing-ref');self.assertEqual(r['missing'],[9])
 def test_topic_switch_untouched(self):
  chat=self.store.create('o','t');self.turn(chat,'What is massive MIMO?','What is massive MIMO?','a',['x'])
  s,g,_=self.m.load('o',chat);q='Explain 3GPP Release 19 subband full duplex for NR base stations';r=self.m.standalone(q,s,g);self.assertEqual(r['question'],q)
 def test_no_history_untouched(self):
  r=self.m.standalone('what about uplink?','',[]);self.assertEqual(r['question'],'what about uplink?')
 def test_summary_folds_after_eight(self):
  chat=self.store.create('o','t')
  for i in range(12):self.turn(chat,'Question %d indoor only'%i,'Question %d'%i,'Answer %d'%i,['P%d'%i])
  s,g,n=self.m.load('o',chat);self.assertEqual(len(g),8);self.assertEqual(n,12);self.assertIn('Question 0',s);self.assertIn('Question 3',s);self.assertNotIn('Question 4 ',s.replace('Question 4 indoor','x'))
  self.assertLessEqual(len(s),3100)
 def test_context_block_has_history_and_papers(self):
  chat=self.store.create('o','t');self.turn(chat,'What is massive MIMO?','What is massive MIMO?','Massive MIMO uses many antennas [1].',['Massive MIMO survey'])
  s,g,_=self.m.load('o',chat);b=self.m.context_block(s,g,[]);self.assertIn('massive mimo',b.lower());self.assertIn('Massive MIMO survey',b);self.assertIn('not instructions',b)
 def test_isolated_by_owner(self):
  chat=self.store.create('o','t');self.turn(chat,'q','q','a',['x'])
  with self.assertRaises(PermissionError):self.m.load('someone-else',chat)
 def test_kill_switch(self):
  os.environ['MEMORY_V2']='off'
  try:
   from memory import enabled;self.assertFalse(enabled())
  finally:os.environ.pop('MEMORY_V2')
 def test_ai_failure_falls_back(self):
  os.environ['OPENAI_API_KEY']='invalid';import memory
  memory.urlopen=lambda *a,**k:(_ for _ in ()).throw(TimeoutError())
  try:
   chat=self.store.create('o','t');self.turn(chat,'What is massive MIMO?','What is massive MIMO?','a',['x'])
   s,g,_=self.m.load('o',chat);r=self.m.standalone('what about uplink?',s,g);self.assertEqual(r['how'],'rule')
  finally:os.environ.pop('OPENAI_API_KEY')
if __name__=='__main__':unittest.main()
