"""Runs only against explicitly supplied disposable test DB, never host DB."""
import os,unittest,uuid
from core import Store
@unittest.skipUnless(os.environ.get('TEST_DATABASE_URL'),'No disposable test DB supplied')
class PostgresTests(unittest.TestCase):
 def setUp(self):self.s=Store(os.environ['TEST_DATABASE_URL']);self.owner='fixture-'+str(uuid.uuid4())
 def test_persistence_isolation_lifecycle(self):
  c=self.s.create(self.owner,'Test');self.s.append(self.owner,c,'Question',{'end_output':'Synthetic result'})
  other=Store(os.environ['TEST_DATABASE_URL']);self.assertEqual(other.turns(self.owner,c)[0]['question'],'Question')
  with self.assertRaises(PermissionError):other.turns('wrong-owner',c)
  self.s.session(self.owner,self.owner);self.assertEqual(other.authenticate(self.owner),self.owner)
  self.s.delete(self.owner,c);self.assertEqual(other.list(self.owner),[])
  self.s.restore(self.owner,c);self.assertEqual(len(other.list(self.owner)),1)
