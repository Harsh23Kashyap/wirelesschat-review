import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from core import Store
import server
class FakeStream:
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def __iter__(self):
  for p in [{'update':{'source_update':{'source':'arxiv','message':'Searching papers'}}},{'update':{'source_output':{'source':'arxiv','result':{'outputs':{'arxiv':{'end_output':'Test'}}}}}},{'outputs':{'tdocs':{'end_output':'More'}}}]:yield ('data: '+json.dumps(p)+'\n').encode()
class GenerationTests(unittest.TestCase):
 def test_no_cap_counts_runs(self):
  with tempfile.TemporaryDirectory() as d:
   s=Store(str(Path(d)/'db'))
   for i in range(20):self.assertEqual(s.reserve_generation('a'),i+1)
   self.assertEqual(s.reserve_generation('b'),21)
 def test_merge_events(self):
  with tempfile.TemporaryDirectory() as d,patch.object(server,'store',Store(str(Path(d)/'db'))),patch.object(server,'remote',return_value={'session_id':'test'}),patch.object(server,'urlopen',return_value=FakeStream()):
   events=[];result=server.generate('q',['arxiv','tdocs'],'t','owner',events.append)
   self.assertEqual(result['outputs']['arxiv']['end_output'],'Test')
   self.assertEqual(events[1]['stage'],'source_update')
   self.assertEqual(events[2]['outputs']['arxiv']['end_output'],'Test')

class CancellationTests(unittest.TestCase):
 def test_cancel_before_remote_never_reserves(self):
  with patch.object(server, "store") as store,patch.object(server,"remote") as remote:
   with self.assertRaises(server.ResearchCancelled):server.generate("q",["arxiv"],"t","owner",cancelled=lambda:True)
   store.reserve_generation.assert_not_called();remote.assert_not_called()
 def test_cancel_closes_stream_without_returning_outputs(self):
  with tempfile.TemporaryDirectory() as d,patch.object(server,"store",Store(str(Path(d)/"db"))),patch.object(server,"remote",return_value={"session_id":"fixture"}),patch.object(server,"urlopen",return_value=FakeStream()):
   calls=[0]
   def stopped():
    calls[0]+=1;return calls[0]>3
   with self.assertRaises(server.ResearchCancelled):server.generate("q",["arxiv"],"t","owner",cancelled=stopped)
