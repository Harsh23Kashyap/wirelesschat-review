import unittest,tempfile,os,sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import Store
import topics,memory

class T(unittest.TestCase):
    def setUp(self):self.s=Store(os.path.join(tempfile.mkdtemp(),'db'))
    def add(self,owner,chat,q,topic=None):
        self.s.append(owner,chat,q,{'outputs':{'arxiv':{'end_output':'answer to '+q}}})
        tid=self.s.turns(owner,chat)[-1]['id']
        if topic:topics.assign(self.s,owner,tid,topic,q)
        return tid
    def test_conversation_spans_chats_and_chats_hold_several(self):
        c1=self.s.create('o','Session one');c2=self.s.create('o','Session two')
        a=topics.new_id();b=topics.new_id()
        self.add('o',c1,'Tell me about ISAC in 3gpp',a);self.add('o',c1,'ISAC options for FR3?',a);self.add('o',c1,'latest on V2V',b)
        self.add('o',c2,'ISAC and sensing accuracy',a)
        self.assertEqual([t['question'] for t in topics.turns_of(self.s,'o',a)],['Tell me about ISAC in 3gpp','ISAC options for FR3?','ISAC and sensing accuracy'])
        self.assertEqual(len(topics.turns_of(self.s,'o',b)),1)
        lst={x['id']:x for x in topics.list_topics(self.s,'o')}
        self.assertEqual(lst[a]['turns'],3);self.assertEqual(lst[a]['chats'],2);self.assertEqual(lst[b]['chats'],1)
        d=topics.decorate(self.s,'o',self.s.turns('o',c1));self.assertEqual([t['topic'] for t in d],[a,a,b])
    def test_legacy_turns_get_one_conversation_per_chat(self):
        c=self.s.create('o','Old chat');self.add('o',c,'q1');self.add('o',c,'q2')
        lst=topics.list_topics(self.s,'o');self.assertEqual(len(lst),1);self.assertEqual(lst[0]['turns'],2);self.assertEqual(lst[0]['title'],'Old chat')
        self.assertEqual(len(topics.list_topics(self.s,'o')),1)
    def test_owner_isolation_and_rename(self):
        c=self.s.create('o1','x');a=topics.new_id();self.add('o1',c,'q',a)
        self.assertFalse(topics.owns(self.s,'o2',a))
        with self.assertRaises(PermissionError):topics.rename(self.s,'o2',a,'hack')
        with self.assertRaises(PermissionError):topics.assign(self.s,'o2','t',a,'x')
        topics.rename(self.s,'o1',a,'ISAC');self.assertEqual(topics.list_topics(self.s,'o1')[0]['title'],'ISAC')
        with self.assertRaises(ValueError):topics.rename(self.s,'o1',a,'  ')
    def test_deleted_chat_drops_out(self):
        c=self.s.create('o','x');a=topics.new_id();self.add('o',c,'q',a);self.s.delete('o',c)
        self.assertEqual(topics.turns_of(self.s,'o',a),[]);self.assertEqual(topics.list_topics(self.s,'o'),[])
    def test_memory_is_scoped_to_conversation_not_chat(self):
        m=memory.Memory(self.s)
        c1=self.s.create('o','s1');c2=self.s.create('o','s2');a=topics.new_id();b=topics.new_id()
        self.add('o',c1,'about ISAC',a);self.add('o',c1,'about V2V',b);self.add('o',c2,'ISAC again',a)
        _,gists,n=m.load('o',c2,scope=a,turns=topics.turns_of(self.s,'o',a))
        self.assertEqual([g['q'] for g in gists],['about ISAC','ISAC again']);self.assertEqual(n,2)
        _,gists,_=m.load('o',c1,scope=b,turns=topics.turns_of(self.s,'o',b))
        self.assertEqual([g['q'] for g in gists],['about V2V'])
if __name__=='__main__':unittest.main()
