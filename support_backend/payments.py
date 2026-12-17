"""Synthetic payment reconciliation; no bank, gateway or device connectivity."""
import secrets
from typing import Literal, Annotated
from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

PAYMENT_SCHEMA = '''
CREATE TABLE IF NOT EXISTS payment_fixtures(
 id TEXT PRIMARY KEY, org TEXT NOT NULL REFERENCES organizations(id),
 owner TEXT NOT NULL REFERENCES members(id), reference TEXT NOT NULL,
 amount_paise INTEGER NOT NULL CHECK(amount_paise BETWEEN 1 AND 10000000),
 status TEXT NOT NULL CHECK(status IN ('REPORTED','SIMULATED_MATCHED','NEEDS_REVIEW')),
 UNIQUE(org,reference));
CREATE TABLE IF NOT EXISTS payment_history(
 id INTEGER PRIMARY KEY, payment TEXT NOT NULL REFERENCES payment_fixtures(id) ON DELETE CASCADE,
 actor TEXT NOT NULL REFERENCES members(id), event TEXT NOT NULL,
 recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS payment_support_links(
 payment TEXT NOT NULL REFERENCES payment_fixtures(id) ON DELETE CASCADE,
 category TEXT NOT NULL CHECK(category IN ('restoration','payment_dispute')),
 ticket TEXT NOT NULL UNIQUE REFERENCES tickets(id) ON DELETE CASCADE,
 PRIMARY KEY(payment,category));
'''
EXPECTED_PAISE = 300000

class Report(BaseModel):
    model_config=ConfigDict(extra='forbid')
    reference: Annotated[str, Field(pattern=r'^LAB-PAY-[A-Z0-9]{1,24}$', max_length=32)]
    amount_paise: Annotated[int, Field(strict=True, ge=1, le=10000000)]

class Reconcile(BaseModel):
    model_config=ConfigDict(extra='forbid')
    fixture_evidence: Literal['matching_demo_receipt','missing_demo_receipt','reversed_demo_receipt']

class SupportRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    category: Literal['restoration','payment_dispute']


def register(app, path, member, connection):
    def find(c,m,payment):
        row=c.execute('SELECT * FROM payment_fixtures WHERE id=? AND org=?',(payment,m['org'])).fetchone()
        if not row or (m['role']=='agent' and row['owner']!=m['id']):
            raise HTTPException(404,'Payment not found')
        return row
    def event(c,row,m,name):
        c.execute('INSERT INTO payment_history(payment,actor,event) VALUES (?,?,?)',(row['id'],m['id'],name))
    def render(c,row):
        return {**dict(row),'currency':'INR','expected_paise':EXPECTED_PAISE,'mode':'SIMULATION_ONLY',
            'actual_payment_verified':False,'actual_restoration_verified':False,
            'history':[dict(r) for r in c.execute('SELECT event,recorded_at FROM payment_history WHERE payment=? ORDER BY id',(row['id'],))],
            'support_requests':[dict(r) for r in c.execute('SELECT l.category,l.ticket,t.status FROM payment_support_links l JOIN tickets t ON t.id=l.ticket WHERE l.payment=? ORDER BY l.category',(row['id'],))]}
    @app.get('/support/payments')
    def listing(m=Depends(member)):
        with connection(path) as c:
            c.execute('BEGIN')
            if m['role']=='agent': rows=c.execute('SELECT * FROM payment_fixtures WHERE org=? AND owner=? ORDER BY id',(m['org'],m['id']))
            else: rows=c.execute('SELECT * FROM payment_fixtures WHERE org=? ORDER BY id',(m['org'],))
            return [render(c,r) for r in rows]
    @app.post('/support/payments',status_code=201)
    def report(data:Report,m=Depends(member)):
        if m['role']=='viewer': raise HTTPException(403,'Read only')
        with connection(path) as c:
            c.execute('BEGIN IMMEDIATE')
            existing=c.execute('SELECT * FROM payment_fixtures WHERE org=? AND reference=?',(m['org'],data.reference)).fetchone()
            if existing:
                if existing['owner']!=m['id'] or existing['amount_paise']!=data.amount_paise:
                    raise HTTPException(409,'Conflicting fixture reference')
                from fastapi.responses import JSONResponse
                return JSONResponse(render(c,existing),status_code=200)
            pid=secrets.token_hex(16)
            c.execute('INSERT INTO payment_fixtures VALUES (?,?,?,?,?,?)',(pid,m['org'],m['id'],data.reference,data.amount_paise,'REPORTED'))
            row=find(c,m,pid); event(c,row,m,'REPORTED')
            return render(c,row)
    @app.post('/support/payments/{payment}/reconcile')
    def reconcile(payment:str,data:Reconcile,m=Depends(member)):
        if m['role']!='admin': raise HTTPException(403,'Admin review required')
        with connection(path) as c:
            c.execute('BEGIN IMMEDIATE'); row=find(c,m,payment)
            matched=data.fixture_evidence=='matching_demo_receipt' and row['amount_paise']==EXPECTED_PAISE
            status='SIMULATED_MATCHED' if matched else 'NEEDS_REVIEW'
            # Repeated identical outcomes do not generate duplicate audit events.
            last=c.execute("SELECT event FROM payment_history WHERE payment=? AND (event LIKE 'SIMULATED_MATCHED:%' OR event LIKE 'NEEDS_REVIEW:%') ORDER BY id DESC LIMIT 1",(payment,)).fetchone()
            name=status+':'+data.fixture_evidence
            if row['status']!=status or last is None or last[0]!=name:
                c.execute('UPDATE payment_fixtures SET status=? WHERE id=? AND org=?',(status,payment,m['org']))
                event(c,row,m,name)
            return render(c,find(c,m,payment))
    @app.post('/support/payments/{payment}/request-support')
    def request_support(payment:str,data:SupportRequest,m=Depends(member)):
        if m['role']=='viewer': raise HTTPException(403,'Read only')
        with connection(path) as c:
            c.execute('BEGIN IMMEDIATE'); row=find(c,m,payment)
            existing=c.execute('SELECT ticket FROM payment_support_links WHERE payment=? AND category=?',(payment,data.category)).fetchone()
            if not existing:
                ticket=secrets.token_hex(16)
                # Recovery requests must remain available regardless of payment state.
                c.execute('INSERT INTO tickets VALUES (?,?,?,?,?)',(ticket,m['org'],row['owner'],data.category,'OPEN'))
                c.execute('INSERT INTO history(ticket,status) VALUES (?,?)',(ticket,'OPEN'))
                c.execute('INSERT INTO payment_support_links VALUES (?,?,?)',(payment,data.category,ticket))
                event(c,row,m,'SUPPORT_REQUEST:'+data.category)
            return render(c,row)
