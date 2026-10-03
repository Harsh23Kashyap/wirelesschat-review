import unittest
from conversation import assemble_context
class OtherDomainFake:
 def normalize(self,result):return {'custom-source':{'answer':result.get('text','')}}
class GenericTests(unittest.TestCase):
 def test_no_wireless_dependency(self):
  text=assemble_context('follow-up',[{'question':'Original question','result':{'text':'Synthetic custom-engine answer'}}],OtherDomainFake().normalize)
  self.assertNotIn('custom-source',text);self.assertIn('Synthetic custom-engine answer',text)
  self.assertNotIn('arxiv',text)
 def test_bounded_unverified_context(self):
  text=assemble_context('follow-up',[{'question':'x'*5000,'result':{'text':'y'*5000}}],OtherDomainFake().normalize)
  self.assertLess(len(text),4200);self.assertIn('unverified',text)

 def test_eight_pairs_have_global_bound(self):
  turns=[{'question':'q'*5000,'result':{'text':'a'*10000}} for _ in range(20)]
  text=assemble_context('Current followup',turns,OtherDomainFake().normalize)
  self.assertLess(len(text),30000);self.assertEqual(text.count('Earlier question:'),8)
  self.assertIn('Current research question: Current followup',text)
