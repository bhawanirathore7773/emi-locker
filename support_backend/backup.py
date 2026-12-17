"""SQLite backup rehearsal for synthetic data only. Restored credentials invalidated."""
import os, secrets, sqlite3
from pathlib import Path
from .service import connection, digest
from .migration_rehearsal import validate_fixtures

def copy_database(source,destination):
    source=Path(source); destination=Path(destination)
    if not source.is_file() or source.is_symlink() or source.suffix != ".sqlite3" or source.resolve()==destination.resolve(): raise ValueError('Separate existing source required')
    fd=os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
    try:
        a = sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)
        try:
            with connection(destination) as b:
                a.backup(b)
                validate_fixtures(b)
                # Remove prior token digests from the copied database only.
                b.execute('PRAGMA secure_delete=ON')
                for row in b.execute('SELECT id FROM members').fetchall():
                    b.execute('UPDATE members SET token_hash=? WHERE id=?',(digest(secrets.token_urlsafe(32)),row[0]))
                b.commit()
                b.execute('VACUUM')
                validate_fixtures(b)
        finally:
            a.close()
    except BaseException:
        destination.unlink(missing_ok=True); raise
    return destination
