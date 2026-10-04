"""Conversations (topics) are independent of chats (sessions): a conversation is one topic and may span several chats.
Additive tables only. Legacy turns get one conversation per chat on first read."""
import json,re,time,uuid

def init(store):
    with store.connect() as c:
        store.schema(c,'CREATE TABLE IF NOT EXISTS topics(id TEXT PRIMARY KEY,owner TEXT,title TEXT,created DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS turn_topics(turn TEXT PRIMARY KEY,topic TEXT); CREATE TABLE IF NOT EXISTS chat_memory(chat TEXT PRIMARY KEY,owner TEXT,summary TEXT,through INTEGER,updated DOUBLE PRECISION,version INTEGER)')

def _title(text):
    t=re.sub(r'\s+',' ',str(text or '')).strip()
    return (t[:80].rstrip()+('…' if len(t)>80 else '')) or 'Conversation'

def new_id():
    return str(uuid.uuid4())

def check(store,owner,topic):
    """A topic id may be new (not yet stored) but must never belong to someone else."""
    init(store)
    with store.connect() as c:
        row=c.execute('SELECT owner FROM topics WHERE id=?',(topic,)).fetchone()
    if row and row['owner']!=owner:raise PermissionError('Conversation unavailable')

def owns(store,owner,topic):
    init(store)
    with store.connect() as c:
        return bool(c.execute('SELECT 1 AS x FROM topics WHERE id=? AND owner=?',(topic,owner)).fetchone())

def assign(store,owner,turn,topic,title=''):
    init(store)
    with store.connect() as c:
        row=c.execute('SELECT owner FROM topics WHERE id=?',(topic,)).fetchone()
        if row and row['owner']!=owner:raise PermissionError('Conversation unavailable')
        if not row:c.execute('INSERT INTO topics VALUES(?,?,?,?)',(topic,owner,_title(title),time.time()))
        c.execute('DELETE FROM turn_topics WHERE turn=?',(turn,))
        c.execute('INSERT INTO turn_topics VALUES(?,?)',(turn,topic))

def ensure_chat(store,owner,chat):
    """Give untagged turns of one chat a legacy conversation (one per chat)."""
    init(store)
    with store.connect() as c:
        rows=c.execute('SELECT t.id AS id,h.title AS title FROM turns t JOIN chats h ON h.id=t.chat WHERE t.chat=? AND h.owner=? AND t.id NOT IN (SELECT turn FROM turn_topics) ORDER BY t.created',(chat,owner)).fetchall()
        if not rows:return
        topic='legacy-'+chat
        if not c.execute('SELECT 1 AS x FROM topics WHERE id=?',(topic,)).fetchone():
            c.execute('INSERT INTO topics VALUES(?,?,?,?)',(topic,owner,_title(rows[0]['title']),time.time()))
        for r in rows:c.execute('INSERT INTO turn_topics VALUES(?,?)',(r['id'],topic))

def ensure_all(store,owner):
    with store.connect() as c:
        chats=[r['id'] for r in c.execute('SELECT id FROM chats WHERE owner=? AND deleted IS NULL',(owner,)).fetchall()]
    for ch in chats:ensure_chat(store,owner,ch)

def topic_of_turns(store,turn_ids):
    if not turn_ids:return {}
    init(store)
    with store.connect() as c:
        return {r['turn']:r['topic'] for r in c.execute('SELECT turn,topic FROM turn_topics WHERE turn IN (%s)'%','.join('?'*len(turn_ids)),tuple(turn_ids))}

def turns_of(store,owner,topic):
    init(store)
    with store.connect() as c:
        rows=c.execute('SELECT t.* FROM turns t JOIN turn_topics tt ON tt.turn=t.id JOIN chats h ON h.id=t.chat WHERE tt.topic=? AND h.owner=? AND h.deleted IS NULL AND t.id NOT IN (SELECT id FROM turn_deletions) ORDER BY t.created',(topic,owner)).fetchall()
        return [dict(r)|{'result':json.loads(r['result'])} for r in rows]

def decorate(store,owner,turns):
    """Add topic id/title to a chat's turns."""
    init(store)
    with store.connect() as c:
        ids=[x['id'] for x in turns]
        tt={r['turn']:r['topic'] for r in c.execute('SELECT turn,topic FROM turn_topics WHERE turn IN (%s)'%','.join('?'*len(ids)),tuple(ids))} if ids else {}
        titles={r['id']:r['title'] for r in c.execute('SELECT id,title FROM topics WHERE owner=?',(owner,))}
    for t in turns:
        t['topic']=tt.get(t['id']);t['topic_title']=titles.get(t['topic'],'')
    return turns

def list_topics(store,owner):
    init(store)
    ensure_all(store,owner)
    with store.connect() as c:
        ts={r['id']:r['title'] for r in c.execute('SELECT id,title FROM topics WHERE owner=?',(owner,))}
        stats={}
        for r in c.execute('SELECT tt.topic AS topic,COUNT(*) AS n,COUNT(DISTINCT t.chat) AS chats,MAX(t.created) AS last FROM turns t JOIN turn_topics tt ON tt.turn=t.id JOIN chats h ON h.id=t.chat WHERE h.owner=? AND h.deleted IS NULL AND t.id NOT IN (SELECT id FROM turn_deletions) GROUP BY tt.topic',(owner,)):
            stats[r['topic']]=(r['n'],r['chats'],r['last'])
        mem={r['chat']:r['summary'] for r in c.execute('SELECT chat,summary FROM chat_memory WHERE owner=?',(owner,))}
    out=[]
    for tid,title in ts.items():
        if tid not in stats:continue
        n,chats,last=stats[tid]
        out.append({'id':tid,'title':title,'turns':n,'chats':chats,'updated':last or 0,'summary':re.sub(r'\s+',' ',mem.get(tid) or '')[:140]})
    out.sort(key=lambda x:-x['updated'])
    return out

def rename(store,owner,topic,title):
    title=str(title).strip()
    if not title or len(title)>140:raise ValueError('Title must be 1-140 characters')
    if not owns(store,owner,topic):raise PermissionError('Conversation unavailable')
    with store.connect() as c:c.execute('UPDATE topics SET title=? WHERE id=? AND owner=?',(title,topic,owner))
