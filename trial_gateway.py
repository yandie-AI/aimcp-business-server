"""Isolated loopback trial ledger. No real funds, no public listener, no business data stored."""
from contextlib import closing
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import secrets
import sqlite3
from uuid import UUID
import engine

def open_trial(path, token, balance=5):
    with closing(sqlite3.connect(path)) as c,c:
        c.execute("CREATE TABLE IF NOT EXISTS account(owner TEXT PRIMARY KEY,balance INTEGER CHECK(balance>=0))")
        c.execute("CREATE TABLE IF NOT EXISTS requests(owner TEXT,rid TEXT,state TEXT,PRIMARY KEY(owner,rid))")
        c.execute("INSERT OR IGNORE INTO account VALUES(?,?)",(sha256(token.encode()).hexdigest(),balance))


def execute(path,token,rid,notes,generate):
    owner=sha256(token.encode()).hexdigest()
    rid=str(UUID(rid))
    if not isinstance(notes,str) or not notes.strip() or len(notes)>8000:
        raise ValueError()
    with closing(sqlite3.connect(path)) as c:
        with c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT state FROM requests WHERE owner=? AND rid=?",(owner,rid)).fetchone():
                raise FileExistsError()
            if not c.execute("UPDATE account SET balance=balance-1 WHERE owner=? AND balance>0",(owner,)).rowcount:
                raise PermissionError()
            c.execute("INSERT INTO requests VALUES(?,?,'pending')",(owner,rid))
        try:
            from portal import validate
            profile=validate(generate(notes))
        except Exception:
            with c:
                c.execute("UPDATE requests SET state='refunded' WHERE owner=? AND rid=?",(owner,rid))
                c.execute("UPDATE account SET balance=balance+1 WHERE owner=?",(owner,))
            raise RuntimeError() from None
        with c:
            c.execute("UPDATE requests SET state='done' WHERE owner=? AND rid=?",(owner,rid))
            return dict(profile=profile,balance=c.execute("SELECT balance FROM account WHERE owner=?",(owner,)).fetchone()[0])


class Trial(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        auth=self.headers.get('Authorization','')
        if self.path!='/draft' or not auth.startswith('Bearer '):
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<100000:
                raise ValueError()
            a=json.loads(self.rfile.read(size))
            result=execute(self.server.path,auth[7:],a['request'],a['notes'],self.server.generate)
        except PermissionError:
            return self.send_error(403)
        except FileExistsError:
            return self.send_error(409)
        except RuntimeError:
            return self.send_error(502)
        except Exception:
            return self.send_error(400)
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())


if __name__=='__main__':
    os.umask(0o077)
    key=os.environ['AIMCP_API_KEY']
    token=os.environ['AIMCP_TRIAL_TOKEN']
    if len(token)<32:
        raise ValueError('Generate a private trial token with 32 random bytes')
    with ThreadingHTTPServer(('127.0.0.1',18772),Trial) as srv:
        srv.path='trial.sqlite'
        open_trial(srv.path,token)
        srv.generate=lambda notes:engine.run(notes,key)
        srv.serve_forever()
