import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import Store
class Parity(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.s=Store(self.d.name+'/db');self.c=self.s.create('a','title');self.s.append('a',self.c,'Q',{'end_output':'A'});self.t=self.s.turns('a',self.c)[0]['id']
 def tearDown(self):self.d.cleanup()
 def test_rename(self):self.s.rename('a',self.c,'new');self.assertEqual(self.s.list('a')[0]['title'],'new')
 def test_rename_owner(self):
  with self.assertRaises(PermissionError):self.s.rename('b',self.c,'new')
 def test_pair_undo(self):self.s.delete_turn('a',self.c,self.t);self.assertEqual(self.s.turns('a',self.c),[]);self.s.restore_turn('a',self.c,self.t);self.assertEqual(len(self.s.turns('a',self.c)),1)
 def test_pair_owner(self):
  with self.assertRaises(PermissionError):self.s.delete_turn('b',self.c,self.t)
 def test_pair_restore_owner(self):
  self.s.delete_turn('a',self.c,self.t)
  with self.assertRaises(PermissionError):self.s.restore_turn('b',self.c,self.t)
