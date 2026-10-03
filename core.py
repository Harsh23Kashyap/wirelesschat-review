"""Reusable conversation state; domain retrieval lives behind an adapter."""
import sqlite3, uuid, json, time
class Store:
 def __init__(self,path):
  self.path=path
  self.pg=path.startswith(("postgres://","postgresql://"))
  with self.connect() as c:self.schema(c,'CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,owner TEXT,title TEXT,deleted DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS turns(id TEXT PRIMARY KEY,chat TEXT,question TEXT,result TEXT,created DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,owner TEXT,expires DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS turn_deletions(id TEXT PRIMARY KEY,deleted DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS profiles(owner TEXT PRIMARY KEY,content TEXT); CREATE TABLE IF NOT EXISTS research_jobs(id TEXT PRIMARY KEY,owner TEXT,state TEXT,payload TEXT,created DOUBLE PRECISION); CREATE TABLE IF NOT EXISTS submissions(owner TEXT,request_key TEXT,fingerprint TEXT,response TEXT,PRIMARY KEY(owner,request_key)); CREATE TABLE IF NOT EXISTS generation_usage(id TEXT PRIMARY KEY,owner TEXT,created DOUBLE PRECISION);')
 def schema(self,c,sql):
  if self.pg:
   for statement in sql.split(';'):
    if statement.strip():c.execute(statement)
  else:c.executescript(sql)
 def connect(self):
  if self.pg:
   import psycopg
   from psycopg.rows import dict_row
   return PgConnection(psycopg.connect(self.path,row_factory=dict_row))
  c=sqlite3.connect(self.path);c.row_factory=sqlite3.Row;return c
 def authenticate(self,token_hash):
  with self.connect() as c:
   row=c.execute('SELECT owner FROM sessions WHERE token_hash=? AND expires>?',(token_hash,time.time())).fetchone()
   if not row:raise PermissionError('Sign in required or session expired')
   return row['owner']
 def session(self,token_hash,owner,ttl=3600):
  with self.connect() as c:
   c.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash,))
   c.execute('INSERT INTO sessions VALUES(?,?,?)',(token_hash,owner,time.time()+min(ttl,3600)))
 def create(self,owner,title):
  i=str(uuid.uuid4())
  with self.connect() as c:c.execute('INSERT INTO chats VALUES(?,?,?,NULL)',(i,owner,title[:140]))
  return i
 def list(self,owner):
  with self.connect() as c:return [dict(r) for r in c.execute('SELECT id,title FROM chats WHERE owner=? AND deleted IS NULL',(owner,))]
 def turns(self,owner,chat):
  with self.connect() as c:
   row=c.execute('SELECT id FROM chats WHERE id=? AND owner=? AND deleted IS NULL',(chat,owner)).fetchone()
   if not row:raise PermissionError('Conversation unavailable')
   return [dict(r)|{'result':json.loads(r['result'])} for r in c.execute('SELECT * FROM turns WHERE chat=? AND id NOT IN (SELECT id FROM turn_deletions) ORDER BY created',(chat,))]
 def append(self,owner,chat,question,result):
  self.turns(owner,chat)
  with self.connect() as c:c.execute('INSERT INTO turns VALUES(?,?,?,?,?)',(str(uuid.uuid4()),chat,question,json.dumps(result),time.time()))
 def delete(self,owner,chat):
  self.turns(owner,chat)
  with self.connect() as c:c.execute('UPDATE chats SET deleted=? WHERE id=? AND owner=?',(time.time(),chat,owner))
 def restore(self,owner,chat):
  with self.connect() as c:
   r=c.execute('SELECT deleted FROM chats WHERE id=? AND owner=?',(chat,owner)).fetchone()
   if not r or not r['deleted'] or time.time()-r['deleted']>30:raise PermissionError('Restore expired')
   c.execute('UPDATE chats SET deleted=NULL WHERE id=? AND owner=?',(chat,owner))

 def rename(self,owner,chat,title):
  self.turns(owner,chat)
  title=str(title).strip()
  if not title or len(title)>140:raise ValueError('Title must be 1-140 characters')
  with self.connect() as c:c.execute('UPDATE chats SET title=? WHERE id=? AND owner=?',(title,chat,owner))
 def delete_turn(self,owner,chat,turn):
  if turn not in [t['id'] for t in self.turns(owner,chat)]:raise PermissionError('Turn unavailable')
  with self.connect() as c:c.execute('INSERT INTO turn_deletions VALUES(?,?)',(turn,time.time()))
 def restore_turn(self,owner,chat,turn):
  self.turns(owner,chat)
  with self.connect() as c:
   row=c.execute('SELECT d.deleted FROM turn_deletions d JOIN turns t ON t.id=d.id WHERE t.id=? AND t.chat=?',(turn,chat)).fetchone()
   if not row or time.time()-row['deleted']>30:raise PermissionError('Restore expired')
   c.execute('DELETE FROM turn_deletions WHERE id=?',(turn,))

 def profile(self,owner,content=None):
  with self.connect() as c:
   if content is not None:
    c.execute('DELETE FROM profiles WHERE owner=?',(owner,))
    c.execute('INSERT INTO profiles VALUES(?,?)',(owner,json.dumps(content)))
   row=c.execute('SELECT content FROM profiles WHERE owner=?',(owner,)).fetchone()
   return json.loads(row['content']) if row else {}
 def job(self,owner,i,state=None,payload=None):
  with self.connect() as c:
   if state=='pending':c.execute('INSERT INTO research_jobs VALUES(?,?,?,?,?)',(i,owner,state,json.dumps(payload),time.time()))
   elif state:
    if state=='running':
     prior=c.execute('SELECT payload FROM research_jobs WHERE id=? AND owner=?',(i,owner)).fetchone()
     if prior:
      previous=json.loads(prior['payload'])
      if previous.get('outputs') and not payload.get('outputs'):payload={**payload,'outputs':previous['outputs']}
    c.execute("UPDATE research_jobs SET state=?,payload=? WHERE id=? AND owner=? AND state!='cancelled'",(state,json.dumps(payload),i,owner))
   row=c.execute('SELECT state,payload FROM research_jobs WHERE id=? AND owner=?',(i,owner)).fetchone()
   if not row:raise PermissionError('Research unavailable')
   return {'job':i,'state':row['state'],'data':json.loads(row['payload'])}
 def complete_research(self,owner,i,question,output,chat,temporary,title):
  with self.connect() as c:
   if not self.pg:c.execute('BEGIN IMMEDIATE')
   row=c.execute('SELECT state FROM research_jobs WHERE id=? AND owner=?'+(' FOR UPDATE' if self.pg else ''),(i,owner)).fetchone()
   if not row or row['state']=='cancelled':return False
   saved=None;turn=None
   if not temporary:
    saved=chat or str(uuid.uuid4());turn=str(uuid.uuid4())
    if not chat:c.execute('INSERT INTO chats VALUES(?,?,?,NULL)',(saved,owner,title[:140]))
    else:
     valid=c.execute('SELECT id FROM chats WHERE id=? AND owner=? AND deleted IS NULL',(chat,owner)).fetchone()
     if not valid:raise PermissionError('Conversation unavailable')
    c.execute('INSERT INTO turns VALUES(?,?,?,?,?)',(turn,saved,question,json.dumps(output),time.time()))
   c.execute("UPDATE research_jobs SET state='complete',payload=? WHERE id=? AND owner=?",(json.dumps({'chat':saved,'result':output,'turn':turn}),i,owner))
   return True

 def cancel_job(self,owner,i):
  with self.connect() as c:
   c.execute("UPDATE research_jobs SET state='cancelled',payload=? WHERE id=? AND owner=? AND state IN ('pending','running')",(json.dumps({'message':'Research stopped. The upstream request may continue and its allowance is not refunded.'}),i,owner))
  return self.job(owner,i)

 def claim_submission(self,owner,key,fingerprint):
  with self.connect() as c:
   inserted=c.execute('INSERT INTO submissions VALUES(?,?,?,NULL) ON CONFLICT(owner,request_key) DO NOTHING',(owner,key,fingerprint)).rowcount
   row=c.execute('SELECT fingerprint,response FROM submissions WHERE owner=? AND request_key=?',(owner,key)).fetchone()
   if row['fingerprint']!=fingerprint:raise ValueError('Submission key was reused for a different request')
   return bool(inserted),json.loads(row['response']) if row['response'] else None
 def finish_submission(self,owner,key,response):
  with self.connect() as c:c.execute('UPDATE submissions SET response=? WHERE owner=? AND request_key=?',(json.dumps(response),owner,key))

 def reserve_generation(self,owner):
  with self.connect() as c:
   if self.pg:c.execute('LOCK TABLE generation_usage IN EXCLUSIVE MODE')
   else:c.execute('BEGIN IMMEDIATE')
   count=c.execute('SELECT COUNT(*) AS n FROM generation_usage').fetchone()['n']
   c.execute('INSERT INTO generation_usage VALUES(?,?,?)',(str(uuid.uuid4()),owner,time.time()))
   return count+1
 def generation_count(self):
  with self.connect() as c:return c.execute('SELECT COUNT(*) AS n FROM generation_usage').fetchone()['n']

class PgConnection:
 def __init__(self,connection):self.connection=connection
 def __enter__(self):self.connection.__enter__();return self
 def __exit__(self,*args):return self.connection.__exit__(*args)
 def execute(self,sql,args=()):return self.connection.execute(sql.replace('?', '%s'),args)
