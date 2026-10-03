import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import Store
from adapters.wireless import WirelessAdapter
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.s=Store(self.tmp.name+'/db');self.c=self.s.create('alice','question')
 def tearDown(self):self.tmp.cleanup()
 def test_owner(self):
  with self.assertRaises(PermissionError):self.s.turns('bob',self.c)
 def test_roundtrip(self):
  self.s.append('alice',self.c,'Q',{'outputs':{'arxiv':{'end_output':'A'}}});self.assertEqual(self.s.turns('alice',self.c)[0]['question'],'Q')
 def test_delete_restore(self):
  self.s.delete('alice',self.c);self.assertEqual(self.s.list('alice'),[]);self.s.restore('alice',self.c);self.assertEqual(len(self.s.list('alice')),1)
 def test_restore_owner(self):
  self.s.delete('alice',self.c)
  with self.assertRaises(PermissionError):self.s.restore('bob',self.c)
 def test_durable_session(self):
  self.s.session('token-hash','alice');second=Store(self.tmp.name+'/db')
  self.assertEqual(second.authenticate('token-hash'),'alice')
 def test_expired_session(self):
  self.s.session('expired','alice',ttl=-1)
  with self.assertRaises(PermissionError):self.s.authenticate('expired')
 def test_sources(self):
  with self.assertRaises(ValueError):WirelessAdapter().source_flags([])
 def test_unknown_source(self):
  with self.assertRaises(ValueError):WirelessAdapter().source_flags(['pubmed'])
 def test_explicit_followup(self):self.assertTrue(WirelessAdapter().resolve_intent('what about latency',['Explain SBFD'])['needs_review'])
 def test_question_context_only(self):self.assertFalse(WirelessAdapter().resolve_intent('Explain SBFD',[])['needs_review'])
 def test_lanes(self):self.assertEqual(set(WirelessAdapter().normalize({'outputs':{'arxiv':{'end_output':'A'},'tdocs':{'end_output':'B'}}})),{'arxiv','tdocs'})
class ContextTests(unittest.TestCase):
 def test_followup_contains_prior_question_and_answer(self):
  q=WirelessAdapter().contextualize('What about latency?',[{'question':'Explain SBFD','result':{'end_output':'Earlier result'}}])
  self.assertIn('Explain SBFD',q);self.assertIn('Earlier result',q);self.assertIn('Current research question: What about latency?',q)
 def test_first_question_unchanged(self):self.assertEqual(WirelessAdapter().contextualize('Explain SBFD',[]),'Explain SBFD')
 def test_context_window(self):
  q=WirelessAdapter().contextualize('now',[{'question':'q'+str(i)} for i in range(10)])
  self.assertNotIn('Earlier question: q0',q);self.assertIn('Earlier question: q9',q)

 def test_answer_only_referent_is_carried(self):
  q=WirelessAdapter().contextualize('How does that method reduce interference?',[{'question':'Which method helps?', 'result':{'outputs':{'arxiv':{'end_output':'Zero-forcing beamforming suppresses interference [1].\nReferences:\n[1] Old citation'}}}}])
  self.assertIn('Zero-forcing beamforming',q);self.assertNotIn('Old citation',q);self.assertIn('not new research evidence',q)
