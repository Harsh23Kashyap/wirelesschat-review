import unittest
from urllib.parse import urlencode
from adapters.runtime import EngineRegistry
from adapters.wireless import WirelessAdapter
class FakeOtherEngine:
 engine_id='test-only-other-engine'
 lanes=('custom-source',)
 def source_flags(self,sources):
  if not sources or any(x not in self.lanes for x in sources):raise ValueError('Unsupported lane')
  return {x:x in sources for x in self.lanes}
 def normalize(self,payload):return {'custom-source':{'answer':payload.get('text','')}}
 def cache_request(self,question,sources):return '/fake-lookup?'+urlencode({'question':question})
class RegistryTests(unittest.TestCase):
 def setUp(self):
  self.r=EngineRegistry();self.r.register(WirelessAdapter());self.r.register(FakeOtherEngine())
 def test_other_domain_context(self):
  p=self.r.prepare('test-only-other-engine','follow up',['custom-source'],[{'question':'original','result':{'text':'Synthetic other-domain answer'}}])
  self.assertIn('Synthetic other-domain answer',p.question);self.assertNotIn('arxiv',p.question)
 def test_wireless_unchanged(self):
  p=self.r.prepare('wirelessnerd','Explain SBFD',['arxiv'],[])
  self.assertEqual(p.question,'Explain SBFD');self.assertTrue(p.request_path.startswith('/db_get/'))
 def test_unknown_engine(self):
  with self.assertRaises(ValueError):self.r.prepare('unknown','Q',['arxiv'],[])
 def test_duplicate_engine(self):
  with self.assertRaises(ValueError):self.r.register(WirelessAdapter())
 def test_cross_domain_lanes(self):
  with self.assertRaises(ValueError):self.r.prepare('test-only-other-engine','Q',['arxiv'],[])
 def test_duplicate_lanes(self):
  with self.assertRaises(ValueError):self.r.prepare('wirelessnerd','Q',['arxiv','arxiv'],[])
