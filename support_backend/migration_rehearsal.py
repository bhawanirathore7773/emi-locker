"""Offline, synthetic support database rehearsal. Never enables production services."""
import argparse
import json
import re
import secrets
import sqlite3
from pathlib import Path
from .integrity import BASE, PAYMENTS, validate_database
from .service import digest

TABLES = sorted(BASE | PAYMENTS)
EVENTS = {'REPORTED', 'SUPPORT_REQUEST:restoration', 'SUPPORT_REQUEST:payment_dispute'} | {
    f'{state}:{evidence}' for state in ('SIMULATED_MATCHED','NEEDS_REVIEW')
    for evidence in ('matching_demo_receipt','missing_demo_receipt','reversed_demo_receipt')
}


def validate_fixtures(c):
    validate_database(c)
    names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if names != set(TABLES):
        raise ValueError('Current synthetic schema required')
    checks = [('organizations','id',r'LAB-[A-Z0-9]{1,24}'),
              ('members','id',r'[0-9a-f]{32}'),('members','token_hash',r'[0-9a-f]{64}'),
              ('tickets','id',r'[0-9a-f]{32}'),('payment_fixtures','id',r'[0-9a-f]{32}'),
              ('payment_fixtures','reference',r'LAB-PAY-[A-Z0-9]{1,24}')]
    for table, column, pattern in checks:
        for (value,) in c.execute(f'SELECT {column} FROM {table}'):
            if not isinstance(value,str) or not re.fullmatch(pattern,value):
                raise ValueError('Non-fixture or invalid record rejected')
    if any(row[0] not in EVENTS for row in c.execute('SELECT event FROM payment_history')):
        raise ValueError('Invalid fixture event')
    if any(row[0] not in ('OPEN','IN_REVIEW','SIMULATED_RESOLVED') for row in c.execute('SELECT status FROM history')):
        raise ValueError('Invalid fixture status')
    if c.execute("SELECT 1 FROM payment_fixtures WHERE typeof(amount_paise) != 'integer' LIMIT 1").fetchone():
        raise ValueError('Non-integer fixture amount')


def rehearse(path):
    """Return counts and verification flags only. No export, identifiers or usable secrets."""
    source = Path(path)
    if not source.is_file() or source.is_symlink() or source.suffix != '.sqlite3':
        raise ValueError('Existing regular synthetic SQLite file required')
    original = sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)
    snapshot = sqlite3.connect(':memory:')
    restored = sqlite3.connect(':memory:')
    try:
        original.backup(snapshot)
        validate_fixtures(snapshot)
        counts = {t:snapshot.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in TABLES}
        hashes = {r[0] for r in snapshot.execute('SELECT token_hash FROM members')}
        for (member,) in snapshot.execute('SELECT id FROM members').fetchall():
            snapshot.execute('UPDATE members SET token_hash=? WHERE id=?',(digest(secrets.token_urlsafe(32)),member))
        snapshot.commit()
        snapshot.backup(restored)
        validate_fixtures(restored)
        if hashes.intersection(r[0] for r in restored.execute('SELECT token_hash FROM members')):
            raise ValueError('Credential revocation failed')
        for table in TABLES:
            columns = [r[1] for r in snapshot.execute(f'PRAGMA table_info({table})') if r[1] != 'token_hash']
            projection = ','.join(columns)
            query = f'SELECT {projection} FROM {table} ORDER BY {projection}'
            if snapshot.execute(query).fetchall() != restored.execute(query).fetchall():
                raise ValueError('Restore mismatch')
        return {'scope':'SYNTHETIC_SUPPORT_ONLY','counts':counts,
                'sqlite_snapshot':'PASS','sqlite_restore':'PASS','copied_credentials_invalidated':True,
                'postgresql_migration':'NOT_RUN','https':'NOT_RUN','production_ready':False}
    finally:
        original.close(); snapshot.close(); restored.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(rehearse(args.database),indent=2))
    except (ValueError,sqlite3.Error,OSError):
        parser.exit(1,'Rehearsal rejected: invalid or unavailable synthetic support database.\n')

if __name__ == '__main__': main()
