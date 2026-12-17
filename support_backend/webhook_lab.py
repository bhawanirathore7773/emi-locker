"""Isolated synthetic receipt verifier. No provider, borrower or device connectivity.
In-memory ledger is intentionally not a production payment store.
"""
import hashlib
import hmac
import json
import re
import threading
import time
from dataclasses import dataclass

class WebhookError(ValueError):
    def __init__(self, status):
        self.status = status
        super().__init__('Synthetic event rejected')

@dataclass(frozen=True)
class Receipt:
    event_id: str
    reference: str
    amount_paise: int
    sequence: int
    kind: str


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate field')
        result[key] = value
    return result


class ReceiptLab:
    def __init__(self, secret: bytes, clock=time.time, capacity=1000):
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError('Use a random lab-only key of at least 32 bytes')
        if type(capacity) is not int or not 1 <= capacity <= 10000:
            raise ValueError('Invalid capacity')
        self._secret, self._clock, self._capacity = secret, clock, capacity
        self._events, self._receipts = {}, {}
        self._lock = threading.Lock()

    def accept(self, raw: bytes, timestamp: str, signature: str):
        if len(raw) > 4096:
            raise WebhookError(413)
        if not re.fullmatch(r'[0-9]{1,12}', timestamp) or not re.fullmatch(r'[a-f0-9]{64}', signature):
            raise WebhookError(401)
        if abs(self._clock() - int(timestamp)) > 300:
            raise WebhookError(401)
        expected = hmac.new(self._secret, timestamp.encode('ascii') + b'.' + raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise WebhookError(401)
        try:
            d = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
            if not isinstance(d, dict) or set(d) != {'event_id','reference','amount_paise','sequence','kind','currency'}:
                raise ValueError()
            if not isinstance(d['event_id'], str) or not re.fullmatch(r'LAB-EVT-[A-Z0-9]{1,24}', d['event_id']):
                raise ValueError()
            if not isinstance(d['reference'], str) or not re.fullmatch(r'LAB-PAY-[A-Z0-9]{1,24}', d['reference']):
                raise ValueError()
            if type(d['amount_paise']) is not int or not 1 <= d['amount_paise'] <= 10000000:
                raise ValueError()
            if type(d['sequence']) is not int or not 1 <= d['sequence'] <= 1000000:
                raise ValueError()
            if d['kind'] not in ('captured','reversed') or d['currency'] != 'INR':
                raise ValueError()
            receipt = Receipt(d['event_id'],d['reference'],d['amount_paise'],d['sequence'],d['kind'])
        except (ValueError, TypeError, RecursionError):
            raise WebhookError(422) from None
        with self._lock:
            old = self._events.get(receipt.event_id)
            if old is not None:
                if old != receipt:
                    raise WebhookError(409)
                return self._result('DUPLICATE')
            previous = self._receipts.get(receipt.reference)
            if previous is None:
                if receipt.kind != 'captured' or receipt.sequence != 1:
                    raise WebhookError(409)
            elif (previous.kind != 'captured' or receipt.kind != 'reversed' or
                  receipt.sequence != previous.sequence + 1 or receipt.amount_paise != previous.amount_paise):
                raise WebhookError(409)
            if len(self._events) >= self._capacity:
                raise WebhookError(503)
            self._events[receipt.event_id] = receipt
            self._receipts[receipt.reference] = receipt
            return self._result('SYNTHETIC_CAPTURE_RECORDED' if receipt.kind == 'captured' else 'SYNTHETIC_REVERSAL_RECORDED')

    @staticmethod
    def _result(status):
        return {'status':status,'mode':'SIMULATION_ONLY','actual_payment_verified':False,'actual_restoration_verified':False}

    def counts(self):
        with self._lock:
            return {'events':len(self._events),'receipts':len(self._receipts),
                    'reversed':sum(r.kind == 'reversed' for r in self._receipts.values())}
