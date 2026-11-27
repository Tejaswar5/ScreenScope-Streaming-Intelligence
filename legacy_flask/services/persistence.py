"""SQLite persistence for anonymous-session conversations, import history and rate limits.

Conversation ownership is scoped to a cryptographically random Flask session id. This
keeps browser sessions isolated without forcing account registration for a portfolio demo.
"""
from __future__ import annotations
import json, sqlite3, time
from pathlib import Path
from contextlib import contextmanager

class Persistence:
    def __init__(self, path: str):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS conversations (
              id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, title TEXT NOT NULL,
              created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_conversations_owner ON conversations(owner_id, updated_at DESC);
            CREATE TABLE IF NOT EXISTS messages (
              id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
              role TEXT NOT NULL CHECK(role IN ('user','assistant')),
              content TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}', created_at INTEGER NOT NULL,
              FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS import_history (
              id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL, status TEXT NOT NULL,
              rows_seen INTEGER NOT NULL DEFAULT 0, rows_loaded INTEGER NOT NULL DEFAULT 0,
              report_json TEXT NOT NULL DEFAULT '{}', created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS rate_events (
              bucket TEXT NOT NULL, event_time INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_rate_events ON rate_events(bucket,event_time);
            ''')

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path, timeout=15)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def list_conversations(self, owner):
        with self.connect() as db:
            rows=db.execute('SELECT id,title,created_at,updated_at FROM conversations WHERE owner_id=? ORDER BY updated_at DESC',(owner,)).fetchall()
            return [dict(r) for r in rows]

    def get_conversation(self, owner, cid):
        with self.connect() as db:
            row=db.execute('SELECT * FROM conversations WHERE id=? AND owner_id=?',(cid,owner)).fetchone()
            if not row: return None
            data=dict(row)
            data['messages']=[dict(r) for r in db.execute('SELECT role,content,metadata_json,created_at FROM messages WHERE conversation_id=? ORDER BY id',(cid,))]
            for m in data['messages']:
                m['metadata']=json.loads(m.pop('metadata_json') or '{}')
            return data

    def save_message(self, owner, cid, title, role, content, metadata=None):
        now=int(time.time())
        with self.connect() as db:
            db.execute('INSERT INTO conversations(id,owner_id,title,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,updated_at=excluded.updated_at WHERE owner_id=excluded.owner_id',(cid,owner,title,now,now))
            row=db.execute('SELECT owner_id FROM conversations WHERE id=?',(cid,)).fetchone()
            if not row or row['owner_id'] != owner: raise PermissionError('Conversation not found.')
            db.execute('INSERT INTO messages(conversation_id,role,content,metadata_json,created_at) VALUES(?,?,?,?,?)',(cid,role,content,json.dumps(metadata or {}),now))

    def rename_conversation(self, owner,cid,title):
        with self.connect() as db:
            cur=db.execute('UPDATE conversations SET title=?,updated_at=? WHERE id=? AND owner_id=?',(title,int(time.time()),cid,owner))
            return cur.rowcount == 1

    def delete_conversation(self, owner,cid):
        with self.connect() as db:
            cur=db.execute('DELETE FROM conversations WHERE id=? AND owner_id=?',(cid,owner))
            return cur.rowcount == 1

    def allow(self,bucket,limit=30,window=60):
        now=int(time.time())
        with self.connect() as db:
            db.execute('DELETE FROM rate_events WHERE event_time < ?', (now-window,))
            count=db.execute('SELECT COUNT(*) FROM rate_events WHERE bucket=? AND event_time>=?',(bucket,now-window)).fetchone()[0]
            if count >= limit: return False
            db.execute('INSERT INTO rate_events(bucket,event_time) VALUES(?,?)',(bucket,now))
            return True

    def log_import(self,filename,status,rows_seen,rows_loaded,report):
        with self.connect() as db:
            cur=db.execute('INSERT INTO import_history(filename,status,rows_seen,rows_loaded,report_json,created_at) VALUES(?,?,?,?,?,?)',(filename,status,rows_seen,rows_loaded,json.dumps(report),int(time.time())))
            return cur.lastrowid

    def imports(self,limit=30):
        with self.connect() as db:
            rows=db.execute('SELECT * FROM import_history ORDER BY id DESC LIMIT ?',(limit,)).fetchall()
            return [{**dict(r),'report':json.loads(r['report_json'])} for r in rows]

    def get_meta(self,key):
        with self.connect() as db:
            row=db.execute('SELECT value FROM app_meta WHERE key=?',(key,)).fetchone()
            return row['value'] if row else None

    def set_meta(self,key,value):
        with self.connect() as db:
            db.execute('INSERT INTO app_meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,str(value)))
