"""Deterministic, isolated lifecycle fixtures. Never targets a registered device."""
from dataclasses import dataclass, field
from typing import Literal
from pydantic import BaseModel, ConfigDict

Scenario = Literal['confirmed_cycle', 'duplicate_request', 'offline', 'provider_failure',
                   'stale_confirmation', 'dispute_restoration', 'permanent_release', 'missing_review']

class LifecycleRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario: Scenario

SCENARIOS = ['confirmed_cycle', 'duplicate_request', 'offline', 'provider_failure',
             'stale_confirmation', 'dispute_restoration', 'permanent_release', 'missing_review']

@dataclass
class Fixture:
    confirmed: str = 'ACTIVE'
    requested: str | None = None
    operation: str = 'IDLE'
    disputed: bool = False
    timeline: list = field(default_factory=list)
    seen: set = field(default_factory=set)
    seq: int = 0

    def record(self, event):
        self.timeline.append(dict(step=len(self.timeline)+1, event=event,
                                  requested=self.requested, confirmed=self.confirmed,
                                  operation=self.operation, disputed=self.disputed))

    def request(self, name, ref, reviewed=False):
        if ref in self.seen:
            self.record('DUPLICATE_IGNORED'); return
        self.seen.add(ref)
        if self.confirmed == 'RELEASED' or (name == 'RESTRICTED' and (self.disputed or not reviewed)):
            self.record('REQUEST_BLOCKED'); return
        self.seq += 1
        self.requested = name
        self.operation = 'PENDING'
        self.record('SYNTHETIC_REQUEST')

    def report(self, seq, outcome):
        if seq != self.seq or self.operation != 'PENDING':
            self.record('STALE_REPORT_IGNORED'); return
        if outcome == 'confirmed':
            self.confirmed = self.requested
            self.operation = 'CONFIRMED'
        else:
            self.operation = 'UNKNOWN' if outcome == 'offline' else 'FAILED'
        self.record('SYNTHETIC_' + outcome.upper())


def run(scenario: Scenario):
    f = Fixture()
    f.record('FIXTURE_STARTED')
    if scenario == 'confirmed_cycle':
        f.request('RESTRICTED','a',True); f.report(1,'confirmed')
        f.request('ACTIVE','b'); f.report(2,'confirmed')
    elif scenario == 'duplicate_request':
        f.request('RESTRICTED','a',True); f.request('RESTRICTED','a',True); f.report(1,'confirmed')
    elif scenario in ('offline','provider_failure'):
        f.request('RESTRICTED','a',True); f.report(1,'offline' if scenario=='offline' else 'failed')
        f.request('ACTIVE','b'); f.report(2,'confirmed')
    elif scenario == 'stale_confirmation':
        f.request('RESTRICTED','a',True); f.request('ACTIVE','b'); f.report(1,'confirmed'); f.report(2,'confirmed')
    elif scenario == 'dispute_restoration':
        f.request('RESTRICTED','a',True); f.report(1,'confirmed')
        f.disputed = True; f.record('DISPUTE_RECORDED')
        f.request('RESTRICTED','b',True); f.request('ACTIVE','c'); f.report(2,'confirmed')
    elif scenario == 'permanent_release':
        f.request('RELEASED','a'); f.report(1,'confirmed'); f.request('RESTRICTED','b',True)
    elif scenario == 'missing_review':
        f.request('RESTRICTED','a')
    else:
        raise ValueError('Unknown scenario')
    return {'scenario':scenario, 'mode':'SYNTHETIC_LIFECYCLE_ONLY', 'real_control':False,
            'actual_device_status':None, 'network_calls':False, 'timeline':f.timeline}
