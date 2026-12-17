"""Offline, synthetic provider acceptance fixtures. No network, credentials or device targets."""
from typing import Literal
from pydantic import BaseModel, ConfigDict

Scenario = Literal['enrollment', 'unsupported', 'provider_unavailable', 'restoration', 'release', 'stale_status', 'wrongful_restriction']

class FixtureRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario: Scenario

# Illustrative provider responses, not vendor protocol or actual device state.
_FIXTURES = {
    'enrollment': ('ENROLLMENT_REPORTED', 'ENROLLMENT_REPORTED', 'Review synthetic enrollment evidence; no real authorization.'),
    'unsupported': ('UNSUPPORTED', 'UNVERIFIED', 'Do not enroll; route to eligibility review.'),
    'provider_unavailable': ('UNAVAILABLE', 'UNKNOWN', 'Do not assume an operation succeeded; offer support.'),
    'restoration': ('ACCESS_RESTORED', 'ACCESS_RESTORED', 'Simulated confirmation of restored access.'),
    'release': ('RELEASE_CONFIRMED', 'RELEASE_CONFIRMED', 'Synthetic terminal release; do not request further management.'),
    'stale_status': ('STALE', 'UNKNOWN', 'Do not treat stale provider data as current.'),
    'wrongful_restriction': ('DISPUTED', 'UNKNOWN', 'Prioritize restoration and customer support; suspend restrictive actions.'),
}

def readiness():
    return {
        'mode': 'OFFLINE_FIXTURES_ONLY', 'live_integration': False,
        'network_calls': False, 'real_control': False,
        'providers': [
            {'name': 'Samsung Knox Guard', 'eligibility': 'UNVERIFIED', 'approval': 'NOT_VERIFIED'},
            {'name': 'Android Device Lock', 'eligibility': 'UNVERIFIED', 'approval': 'NOT_VERIFIED'},
        ],
        'required_evidence': ['Eligible financing organization', 'Written provider approval', 'Model-specific eligibility', 'Customer disclosure and consent', 'Legal and essential-access review', 'Verified restoration and permanent release'],
        'scenarios': list(_FIXTURES),
    }

def preview(scenario: Scenario):
    reported, interpreted, guidance = _FIXTURES[scenario]
    return {'scenario': scenario, 'mode': 'OFFLINE_FIXTURES_ONLY', 'reported_status': reported,
            'interpreted_status': interpreted, 'guidance': guidance, 'real_control': False,
            'confirmed_real_device_status': None}
