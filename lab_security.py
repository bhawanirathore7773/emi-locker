"""Local demo safety controls, not a production security boundary."""
import base64
import hashlib
import re
import threading
import time
from collections import deque
from starlette.responses import JSONResponse

class LocalAuthLimit:
    """Bounded process-wide failed-admin budget, deliberately local only."""
    def __init__(self, limit=30, window=60, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.failures = deque()
        self.lock = threading.Lock()

    def allow(self, valid):
        with self.lock:
            now = self.clock()
            while self.failures and self.failures[0] <= now - self.window:
                self.failures.popleft()
            if len(self.failures) >= self.limit:
                return False
            if not valid:
                self.failures.append(now)
            return True


def page_csp(pages):
    def hashes(tag):
        snippets = [m for page in pages for m in re.findall(fr'<{tag}>(.*?)</{tag}>', page, re.S)]
        return ' '.join(sorted({"'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in snippets})) or "'none'"
    return ("default-src 'none'; script-src " + hashes('script') + "; style-src " + hashes('style') +
            "; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'")


class BodyLimit:
    """Reject oversized request bodies including requests without Content-Length."""
    def __init__(self, app, limit=16384):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] != 'POST':
            return await self.app(scope, receive, send)
        async def reject():
            await JSONResponse({'detail':'Request too large'}, status_code=413, headers={'Cache-Control':'no-store'})(scope, receive, send)
        headers = [v for k,v in scope['headers'] if k == b'content-length']
        if headers and (len(headers) != 1 or not headers[0].isdigit() or len(headers[0]) > 10 or int(headers[0]) > self.limit):
            return await reject()
        body = bytearray()
        while True:
            msg = await receive()
            if msg['type'] == 'http.disconnect':
                return
            chunk = msg.get('body', b'')
            if len(body) + len(chunk) > self.limit:
                return await reject()
            body.extend(chunk)
            if not msg.get('more_body', False):
                break
        delivered = False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {'type':'http.request', 'body':bytes(body), 'more_body':False}
            return await receive()
        await self.app(scope, replay, send)
