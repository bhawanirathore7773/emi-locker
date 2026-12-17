"""Logical integrity checks for disposable support databases."""
BASE = {'organizations', 'members', 'tickets', 'history'}
PAYMENTS = {'payment_fixtures', 'payment_history', 'payment_support_links'}


def validate_database(c):
    if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or c.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('Invalid support database')
    names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if names not in (BASE, BASE | PAYMENTS):
        raise ValueError('Unexpected support schema')
    checks = ["SELECT 1 FROM tickets t JOIN members m ON t.owner=m.id WHERE t.org<>m.org"]
    if names == BASE | PAYMENTS:
        checks += [
            "SELECT 1 FROM payment_fixtures p JOIN members m ON p.owner=m.id WHERE p.org<>m.org",
            "SELECT 1 FROM payment_history h JOIN payment_fixtures p ON h.payment=p.id JOIN members m ON h.actor=m.id WHERE p.org<>m.org",
            "SELECT 1 FROM payment_support_links l JOIN payment_fixtures p ON l.payment=p.id JOIN tickets t ON l.ticket=t.id WHERE p.org<>t.org OR p.owner<>t.owner OR l.category<>t.category",
        ]
    if any(c.execute(query + ' LIMIT 1').fetchone() for query in checks):
        raise ValueError('Support ownership integrity violation')
