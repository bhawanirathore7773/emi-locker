"""Local-only support API. No real device IDs, commands, payments or OEM access."""
import hashlib
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .payments import PAYMENT_SCHEMA, register as register_payments
from .integrity import validate_database
from lab_security import BodyLimit

SCHEMA = '''
CREATE TABLE IF NOT EXISTS organizations(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY, org TEXT NOT NULL REFERENCES organizations(id), role TEXT NOT NULL CHECK(role IN ('admin','agent','viewer')), token_hash TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, org TEXT NOT NULL REFERENCES organizations(id), owner TEXT NOT NULL, category TEXT NOT NULL CHECK(category IN ('restoration','payment_dispute','permanent_release')), status TEXT NOT NULL CHECK(status IN ('OPEN','IN_REVIEW','SIMULATED_RESOLVED')), FOREIGN KEY(owner) REFERENCES members(id));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, ticket TEXT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE, status TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS tickets_org ON tickets(org,id);
'''

def digest(value): return hashlib.sha256(value.encode()).hexdigest()

@contextmanager
def connection(path):
    c = sqlite3.connect(path, timeout=5)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        with c: yield c
    finally: c.close()

def initialize(path):
    path=Path(path)
    if not path.exists():
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
    if os.name=='posix': path.chmod(0o600)
    with connection(path) as c:
        existing = c.execute("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1").fetchone()
        if existing: validate_database(c)
        c.executescript(SCHEMA + PAYMENT_SCHEMA)
        validate_database(c)

def add_fixture_member(path,org,role):
    if not re.fullmatch(r'LAB-[A-Z0-9]{1,24}',org) or role not in ('admin','agent','viewer'):
        raise ValueError('Synthetic organization and valid role required')
    token=secrets.token_urlsafe(32); member=secrets.token_hex(16)
    with connection(path) as c:
        c.execute('INSERT OR IGNORE INTO organizations VALUES (?)',(org,))
        c.execute('INSERT INTO members VALUES (?,?,?,?)',(member,org,role,digest(token)))
    return token

class NewTicket(BaseModel):
    model_config=ConfigDict(extra='forbid')
    category: Literal['restoration','payment_dispute','permanent_release']

class Update(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action: Literal['review','record_simulated_resolution']


def create_app(path):
    initialize(path)
    app=FastAPI(title='Local synthetic support service',docs_url=None,redoc_url=None,openapi_url=None)
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse
    @app.exception_handler(RequestValidationError)
    async def invalid(request,exc):
        return JSONResponse({'detail':'Invalid request fields'},status_code=422)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])
    app.add_middleware(BodyLimit)
    @app.middleware('http')
    async def protect_response(request, call_next):
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response
    bearer=HTTPBearer(auto_error=False)
    def member(request: Request, creds: HTTPAuthorizationCredentials|None=Depends(bearer)):
        if len(request.headers.getlist("authorization")) != 1:
            raise HTTPException(401,"Invalid credentials")
        if not creds or not re.fullmatch(r'[A-Za-z0-9_-]{43}',creds.credentials): raise HTTPException(401,'Invalid credentials')
        with connection(path) as c:
            row=c.execute('SELECT id,org,role FROM members WHERE token_hash=?',(digest(creds.credentials),)).fetchone()
        if not row: raise HTTPException(401,'Invalid credentials')
        return dict(row)
    def visible(c,m):
        if m['role']=='agent': return c.execute('SELECT * FROM tickets WHERE org=? AND owner=? ORDER BY id',(m['org'],m['id'])).fetchall()
        return c.execute('SELECT * FROM tickets WHERE org=? ORDER BY id',(m['org'],)).fetchall()
    def render(c,row):
        return {**dict(row),'history':[r[0] for r in c.execute('SELECT status FROM history WHERE ticket=? ORDER BY id',(row['id'],))],'mode':'SIMULATION_ONLY','actual_restoration_verified':False,'actual_release_verified':False}
    @app.get('/support/tickets')
    def listing(m=Depends(member)):
        with connection(path) as c: return [render(c,r) for r in visible(c,m)]
    @app.post('/support/tickets',status_code=201)
    def create(data:NewTicket,m=Depends(member)):
        if m['role']=='viewer': raise HTTPException(403,'Read only')
        t=secrets.token_hex(16)
        with connection(path) as c:
            c.execute('INSERT INTO tickets VALUES (?,?,?,?,?)',(t,m['org'],m['id'],data.category,'OPEN'))
            c.execute('INSERT INTO history(ticket,status) VALUES (?,?)',(t,'OPEN'))
            return render(c,c.execute('SELECT * FROM tickets WHERE id=?',(t,)).fetchone())
    @app.post('/support/tickets/{ticket}/update')
    def update(ticket:str,data:Update,m=Depends(member)):
        if m['role']=='viewer': raise HTTPException(403,'Read only')
        with connection(path) as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT * FROM tickets WHERE id=? AND org=?',(ticket,m['org'])).fetchone()
            if not row or (m['role']=='agent' and row['owner']!=m['id']): raise HTTPException(404,'Ticket not found')
            if data.action=='record_simulated_resolution' and m['role']!='admin': raise HTTPException(403,'Admin review required')
            transition={('OPEN','review'):'IN_REVIEW',('IN_REVIEW','record_simulated_resolution'):'SIMULATED_RESOLVED'}
            status=transition.get((row['status'],data.action))
            if not status: raise HTTPException(409,'Invalid transition')
            c.execute('UPDATE tickets SET status=? WHERE id=? AND org=?',(status,ticket,m['org']))
            c.execute('INSERT INTO history(ticket,status) VALUES (?,?)',(ticket,status))
            return render(c,c.execute('SELECT * FROM tickets WHERE id=?',(ticket,)).fetchone())
    register_payments(app,path,member,connection)
    return app
