"""Offline customer-protection evidence evaluator. Not an OEM protocol or adapter."""
from typing import Literal, get_args
from pydantic import BaseModel, ConfigDict

Scenario = Literal['enrollment_sample', 'unsupported_model', 'timeout', 'malformed_response',
                   'access_denied', 'rate_limited', 'restoration_sample', 'restoration_pending',
                   'release_sample', 'release_pending', 'essential_access_missing', 'dispute']
SCENARIOS = get_args(Scenario)

class SandboxRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    scenario: Scenario

# These values are invented for this lab; they do not map to an OEM wire format.
_CASES = {
    'enrollment_sample': ('ENROLLMENT_SAMPLE', 'REVIEW_REQUIRED', 'A sample is not enrollment authorization.'),
    'unsupported_model': ('UNSUPPORTED', 'REVIEW_REQUIRED', 'Stop onboarding; verify exact model eligibility.'),
    'timeout': ('TIMEOUT', 'UNKNOWN', 'Do not infer success; escalate customer support if access is affected.'),
    'malformed_response': ('INVALID_SAMPLE', 'UNKNOWN', 'Reject malformed evidence without displaying raw payloads.'),
    'access_denied': ('ACCESS_DENIED', 'UNKNOWN', 'Contact authorised provider support; do not bypass approval.'),
    'rate_limited': ('RATE_LIMITED', 'UNKNOWN', 'Avoid repeated requests; prioritize independent customer support.'),
    'restoration_sample': ('RESTORATION_SAMPLE', 'SYNTHETIC_RESTORATION', 'Sample only; actual access must be independently verified.'),
    'restoration_pending': ('RESTORATION_PENDING', 'UNKNOWN', 'Do not close a customer issue until access is confirmed.'),
    'release_sample': ('RELEASE_SAMPLE', 'SYNTHETIC_RELEASE', 'Sample only; confirm permanent release independently.'),
    'release_pending': ('RELEASE_PENDING', 'UNKNOWN', 'Escalate release; do not claim management has ended.'),
    'essential_access_missing': ('PROTECTION_EVIDENCE_MISSING', 'REVIEW_REQUIRED', 'Stop acceptance; verify emergency and essential access.'),
    'dispute': ('CUSTOMER_DISPUTE', 'REVIEW_REQUIRED', 'Prioritize restoration and independent human review.'),
}


def readiness():
    return {'mode':'LOCAL_SYNTHETIC_ONLY', 'live_integration':False, 'real_control':False,
            'network_calls':False, 'vendor_sandbox_verified':False,
            'scenarios':list(SCENARIOS), 'gates':[
                {'item':item,'status':'NOT_VERIFIED'} for item in (
                    'Written provider test authorization', 'Provider-designated test environment',
                    'Eligible dedicated test hardware', 'Essential and emergency access',
                    'Customer restoration and dispute resolution', 'Permanent release evidence',
                    'Independent security and compliance review') ]}


def evaluate(scenario: Scenario):
    observation, interpretation, guidance = _CASES[scenario]
    return {'scenario':scenario,'mode':'LOCAL_SYNTHETIC_ONLY','observation':observation,
            'interpretation':interpretation,'guidance':guidance,'actual_device_status':None,
            'acceptance':'NOT_VERIFIED','real_control':False,'network_calls':False,
            'vendor_sandbox_verified':False}
