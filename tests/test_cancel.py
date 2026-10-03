import unittest,tempfile
from core import Store
class CancelTests(unittest.TestCase):
 def test_stop_never_saves_or_changes_state(self):
  with tempfile.TemporaryDirectory() as d:
   s=Store(d+'/db');s.job('owner','job','pending',{});s.cancel_job('owner','job')
   s.job('owner','job','running',{'stage':'late'})
   self.assertFalse(s.complete_research('owner','job','question',{'outputs':{}},None,False,'title'))
   self.assertEqual(s.job('owner','job')['state'],'cancelled');self.assertEqual(s.list('owner'),[])
 def test_complete_is_atomic(self):
  with tempfile.TemporaryDirectory() as d:
   s=Store(d+'/db');s.job('owner','job','pending',{})
   self.assertTrue(s.complete_research('owner','job','question',{'outputs':{}},None,False,'title'))
   self.assertEqual(len(s.list('owner')),1);self.assertEqual(s.cancel_job('owner','job')['state'],'complete')

 def test_partial_outputs_survive_progress(self):
  with tempfile.TemporaryDirectory() as d:
   s=Store(d+'/db');s.job('owner','job','pending',{})
   s.job('owner','job','running',{'outputs':{'arxiv':{'end_output':'Ready'}}})
   s.job('owner','job','running',{'stage':'search','message':'Next source'})
   self.assertEqual(s.job('owner','job')['data']['outputs']['arxiv']['end_output'],'Ready')
