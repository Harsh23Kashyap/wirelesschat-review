"""Sidebar data: pins, memory summary subtitle, activity time. Additive tables only."""
import re,time,json

def init(store):
    with store.connect() as c:
        store.schema(c,'CREATE TABLE IF NOT EXISTS chat_pins(chat TEXT PRIMARY KEY,owner TEXT,pinned DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS turn_gists(turn TEXT PRIMARY KEY,chat TEXT,gist TEXT,ai INTEGER,created DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS chat_memory(chat TEXT PRIMARY KEY,owner TEXT,summary TEXT,through INTEGER,updated DOUBLE PRECISION,version INTEGER)')

def _short(text,n):
    text=re.sub(r'\s+',' ',str(text or '')).strip()
    return text if len(text)<=n else text[:n-1].rstrip()+'…'

def list_chats(store,owner):
    init(store)
    with store.connect() as c:
        chats=[dict(r) for r in c.execute('SELECT id,title FROM chats WHERE owner=? AND deleted IS NULL',(owner,))]
        pins={r['chat']:r['pinned'] for r in c.execute('SELECT chat,pinned FROM chat_pins WHERE owner=?',(owner,))}
        mem={r['chat']:r['summary'] for r in c.execute('SELECT chat,summary FROM chat_memory WHERE owner=?',(owner,))}
        stats={}
        for r in c.execute('SELECT t.chat AS chat,COUNT(*) AS n,MAX(t.created) AS last FROM turns t JOIN chats h ON h.id=t.chat WHERE h.owner=? AND h.deleted IS NULL AND t.id NOT IN (SELECT id FROM turn_deletions) GROUP BY t.chat',(owner,)):
            stats[r['chat']]=(r['n'],r['last'])
        gist={}
        for r in c.execute('SELECT g.chat AS chat,g.gist AS gist FROM turn_gists g JOIN chats h ON h.id=g.chat WHERE h.owner=? AND h.deleted IS NULL ORDER BY g.created',(owner,)):
            try:gist[r['chat']]=json.loads(r['gist'])
            except Exception:pass
        lastq={}
        for r in c.execute('SELECT t.chat AS chat,t.question AS question,t.created AS created FROM turns t JOIN chats h ON h.id=t.chat WHERE h.owner=? AND h.deleted IS NULL AND t.id NOT IN (SELECT id FROM turn_deletions) ORDER BY t.created',(owner,)):
            lastq[r['chat']]=r['question']
    out=[]
    for ch in chats:
        n,last=stats.get(ch['id'],(0,0))
        g=gist.get(ch['id']) or {}
        ents=[str(x) for x in (g.get('entities') or [])[:4]]
        fallback=('Covers: '+', '.join(ents)) if ents else _short(g.get('digest') or g.get('a'),140)
        summary=_short(mem.get(ch['id']) or fallback,140)
        out.append({'id':ch['id'],'title':ch['title'],'pinned':bool(pins.get(ch['id'])),'turns':n,'updated':last or 0,
                    'subtitle':summary or _short(lastq.get(ch['id']),140),'from_memory':bool(summary)})
    out.sort(key=lambda x:(not x['pinned'],-x['updated']))
    return out

def set_pin(store,owner,chat,on):
    init(store)
    store.turns(owner,chat)
    with store.connect() as c:
        c.execute('DELETE FROM chat_pins WHERE chat=? AND owner=?',(chat,owner))
        if on:c.execute('INSERT INTO chat_pins VALUES(?,?,?)',(chat,owner,time.time()))
