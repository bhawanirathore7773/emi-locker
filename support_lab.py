"""Local synthetic support records; never contacts a device or vendor."""
import secrets, time
from typing import Literal
from pydantic import BaseModel, ConfigDict
from fastapi import HTTPException

Category = Literal['restoration', 'payment_dispute', 'permanent_release']
class TicketRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    category: Category
class AdminTicketRequest(TicketRequest):
    device: str
class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    action: Literal['review', 'await_evidence', 'record_simulated_resolution', 'reopen']

TRANSITIONS = {
    'OPEN': {'review':'IN_REVIEW'},
    'IN_REVIEW': {'await_evidence':'AWAITING_EVIDENCE','record_simulated_resolution':'SIMULATED_RESOLVED'},
    'AWAITING_EVIDENCE': {'review':'IN_REVIEW'},
    'SIMULATED_RESOLVED': {'reopen':'OPEN'},
}

def init_support(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS support_tickets (
        id TEXT PRIMARY KEY, device TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
        category TEXT NOT NULL, status TEXT NOT NULL, created_at INTEGER NOT NULL,
        updated_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS support_history (
        id INTEGER PRIMARY KEY, ticket TEXT NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
        status TEXT NOT NULL, ts INTEGER NOT NULL);
        CREATE UNIQUE INDEX IF NOT EXISTS support_one_open ON support_tickets(device,category)
        WHERE status!='SIMULATED_RESOLVED';''')

def serialize(c, row):
    return {**dict(row), 'history':[dict(r) for r in c.execute('SELECT status,ts FROM support_history WHERE ticket=? ORDER BY id',(row['id'],))], 'mode':'SIMULATION_ONLY','actual_restoration_verified':False,'actual_release_verified':False}

def create(c, device, category):
    if not c.execute('SELECT 1 FROM devices WHERE id=? AND state!=\'RELEASED\'', (device,)).fetchone():
        raise HTTPException(404,'Active demo device not found')
    existing=c.execute("SELECT * FROM support_tickets WHERE device=? AND category=? AND status!='SIMULATED_RESOLVED'",(device,category)).fetchone()
    if existing: return serialize(c,existing)
    if c.execute('SELECT COUNT(*) FROM support_tickets WHERE device=?',(device,)).fetchone()[0]>=30:
        raise HTTPException(409,'Demo support record limit reached')
    ticket=secrets.token_hex(16); now=int(time.time())
    c.execute('INSERT INTO support_tickets VALUES (?,?,?,?,?,?)',(ticket,device,category,'OPEN',now,now))
    c.execute('INSERT INTO support_history(ticket,status,ts) VALUES (?,?,?)',(ticket,'OPEN',now))
    return serialize(c,c.execute('SELECT * FROM support_tickets WHERE id=?',(ticket,)).fetchone())

def list_tickets(c, device=None):
    if device is None: rows=c.execute('SELECT * FROM support_tickets ORDER BY rowid DESC LIMIT 100').fetchall()
    else: rows=c.execute('SELECT * FROM support_tickets WHERE device=? ORDER BY rowid DESC',(device,)).fetchall()
    return [serialize(c,r) for r in rows]

def update(c,ticket,action):
    row=c.execute('SELECT * FROM support_tickets WHERE id=?',(ticket,)).fetchone()
    if not row: raise HTTPException(404,'Ticket not found')
    status=TRANSITIONS.get(row['status'],{}).get(action)
    if not status: raise HTTPException(409,'Invalid support transition')
    if c.execute('SELECT COUNT(*) FROM support_history WHERE ticket=?',(ticket,)).fetchone()[0]>=60:
        raise HTTPException(409,'Demo history limit reached')
    if status=='OPEN' and c.execute("SELECT 1 FROM support_tickets WHERE device=? AND category=? AND status!='SIMULATED_RESOLVED' AND id!=?",(row['device'],row['category'],ticket)).fetchone():
        raise HTTPException(409,'Another open ticket exists')
    now=int(time.time())
    c.execute('UPDATE support_tickets SET status=?,updated_at=? WHERE id=?',(status,now,ticket))
    c.execute('INSERT INTO support_history(ticket,status,ts) VALUES (?,?,?)',(ticket,status,now))
    return serialize(c,c.execute('SELECT * FROM support_tickets WHERE id=?',(ticket,)).fetchone())
