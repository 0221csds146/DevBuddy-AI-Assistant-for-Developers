import sqlite3,uuid,json
from .config import ROOT
DB=ROOT/'devbuddy.sqlite3'
def connect():
    c=sqlite3.connect(DB,timeout=20)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c
def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL, password BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),title TEXT DEFAULT 'New chat',updated TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,chat_id TEXT NOT NULL REFERENCES chats(id),role TEXT NOT NULL,content TEXT NOT NULL,model TEXT DEFAULT '',tokens INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS preferences(user_id TEXT NOT NULL REFERENCES users(id),key TEXT NOT NULL,value TEXT NOT NULL,PRIMARY KEY(user_id,key));
        CREATE TABLE IF NOT EXISTS cache_metrics(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT NOT NULL,kind TEXT NOT NULL,hit INTEGER NOT NULL,tokens_saved INTEGER DEFAULT 0,created TEXT DEFAULT CURRENT_TIMESTAMP);''')
def new_chat(uid):
    cid=str(uuid.uuid4())
    with connect() as c:c.execute('INSERT INTO chats(id,user_id) VALUES(?,?)',(cid,uid))
    return cid
def chats(uid):
    with connect() as c:return [dict(x) for x in c.execute('SELECT * FROM chats WHERE user_id=? ORDER BY updated DESC',(uid,))]
def history(uid,cid):
    with connect() as c:
        if not c.execute('SELECT 1 FROM chats WHERE id=? AND user_id=?',(cid,uid)).fetchone():raise PermissionError('Chat not owned by user')
        return [dict(x) for x in c.execute('SELECT m.* FROM messages m JOIN chats c ON c.id=m.chat_id WHERE c.user_id=? AND c.id=? ORDER BY m.id',(uid,cid))]
def add(uid,cid,role,text,model='',tokens=0):
    history(uid,cid)
    with connect() as c:
        c.execute('INSERT INTO messages(chat_id,role,content,model,tokens) VALUES(?,?,?,?,?)',(cid,role,text,model,tokens))
        c.execute("UPDATE chats SET title=CASE WHEN title='New chat' AND ?='user' THEN ? ELSE title END,updated=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",(role,text[:55],cid,uid))
def delete(uid,cid):
    history(uid,cid)
    with connect() as c:
        c.execute('DELETE FROM messages WHERE chat_id=?',(cid,))
        c.execute('DELETE FROM chats WHERE id=? AND user_id=?',(cid,uid))
def pref(uid):
    with connect() as c:return {r['key']:r['value'] for r in c.execute('SELECT key,value FROM preferences WHERE user_id=?',(uid,))}
def set_pref(uid,key,value):
    with connect() as c:c.execute('INSERT INTO preferences VALUES(?,?,?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value',(uid,key,value))
def metric(uid,kind,hit,saved=0):
    with connect() as c:c.execute('INSERT INTO cache_metrics(user_id,kind,hit,tokens_saved) VALUES(?,?,?,?)',(uid,kind,int(hit),int(saved)))
def metrics(uid):
    with connect() as c:return [dict(x) for x in c.execute('SELECT kind,COUNT(*) requests,SUM(hit) hits,SUM(tokens_saved) saved FROM cache_metrics WHERE user_id=? GROUP BY kind',(uid,))]
