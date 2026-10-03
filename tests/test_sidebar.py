import unittest,tempfile,os,sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import Store
import sidebar
class T(unittest.TestCase):
    def setUp(self):
        self.s=Store(os.path.join(tempfile.mkdtemp(),'db'))
    def test_pin_order_subtitle_and_isolation(self):
        a=self.s.create('o1','First');b=self.s.create('o1','Second');other=self.s.create('o2','Other')
        self.s.append('o1',a,'what is sbfd?',{});self.s.append('o1',b,'what is mimo?',{})
        rows=sidebar.list_chats(self.s,'o1')
        self.assertEqual({r['id'] for r in rows},{a,b})
        self.assertEqual([r['subtitle'] for r in rows if r['id']==a],['what is sbfd?'])
        sidebar.set_pin(self.s,'o1',a,True)
        rows=sidebar.list_chats(self.s,'o1');self.assertEqual(rows[0]['id'],a);self.assertTrue(rows[0]['pinned'])
        with self.assertRaises(PermissionError):sidebar.set_pin(self.s,'o1',other,True)
        sidebar.set_pin(self.s,'o1',a,False);self.assertFalse(any(r['pinned'] for r in sidebar.list_chats(self.s,'o1')))
    def test_memory_summary_wins(self):
        a=self.s.create('o1','T');self.s.append('o1',a,'q',{})
        import memory;memory.Memory(self.s)
        with self.s.connect() as c:c.execute('INSERT INTO chat_memory VALUES(?,?,?,?,?,?)',(a,'o1','Discussing SBFD coverage',1,0,1))
        r=sidebar.list_chats(self.s,'o1')[0];self.assertEqual(r['subtitle'],'Discussing SBFD coverage');self.assertTrue(r['from_memory'])
    def test_gist_subtitle(self):
        a=self.s.create('o1','T');self.s.append('o1',a,'q',{})
        import memory,json;m=memory.Memory(self.s);m.save_gist('t1',a,{'q':'q','a':'x','entities':['SBFD','TDD']})
        r=sidebar.list_chats(self.s,'o1')[0];self.assertEqual(r['subtitle'],'Covers: SBFD, TDD');self.assertTrue(r['from_memory'])
    def test_regenerate_depth_notes(self):
        import server;self.assertEqual(set(server.DEPTH_NOTES),{'quick','deep'})
if __name__=='__main__':unittest.main()
