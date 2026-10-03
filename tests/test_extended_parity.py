import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import Store
from server import topic_title
class ParityTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.s=Store(self.tmp.name+'/db.sqlite')
 def tearDown(self):self.tmp.cleanup()
 def test_profile_persist_clear(self):
  self.s.profile('tester',{'goal':'Indoor network'});self.assertEqual(self.s.profile('tester')['goal'],'Indoor network');self.s.profile('tester',{});self.assertEqual(self.s.profile('tester'),{})
 def test_durable_job(self):
  self.s.job('tester','job','pending',{});self.s.job('tester','job','running',{'stage':'search'});self.s.job('tester','job','complete',{'result':{'outputs':{}}});self.assertEqual(self.s.job('tester','job')['state'],'complete')
  with self.assertRaises(PermissionError):self.s.job('other','job')
 def test_ai_heading_title_no_extra_call(self):
  self.assertEqual(topic_title('Question',{'outputs':{'arxiv':{'end_output':'### Indoor Deployment Tradeoffs\nAnswer'}}}),'Indoor Deployment Tradeoffs')
  self.assertEqual(topic_title('Question',{'outputs':{'arxiv':{'end_output':'### Introduction\nAnswer'}}}),'Question')
