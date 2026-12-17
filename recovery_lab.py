"""Synthetic customer recovery examples. No device targets, credentials or network."""
from typing import Literal, get_args
from pydantic import BaseModel, ConfigDict

Scenario = Literal['offline_customer', 'payment_restoration', 'provider_unavailable',
                   'expired_session', 'release_unconfirmed', 'release_confirmed',
                   'wrongful_restriction', 'lost_key']
SCENARIOS = list(get_args(Scenario))

class RecoveryRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario: Scenario

# Each step is a synthetic observation and suggested support response, not an action.
_CASES = {
    'offline_customer': [('OFFLINE','UNKNOWN','Do not infer default from lack of connectivity.'),
                         ('SUPPORT_OPEN','UNKNOWN','Offer independent customer support and preserve essential access.'),
                         ('RESTORATION_REPORTED','ACTIVE','Synthetic recovery confirmation only.')],
    'payment_restoration': [('PAYMENT_REPORTED','UNKNOWN','Reconcile with the lender; avoid duplicate collection.'),
                            ('RESTORATION_PENDING','UNKNOWN','Escalate restoration; do not claim access restored.'),
                            ('RESTORATION_REPORTED','ACTIVE','Synthetic restoration confirmation only.')],
    'provider_unavailable': [('PROVIDER_UNAVAILABLE','UNKNOWN','Offer independent support; suspend restrictive actions.'),
                             ('ESCALATED','UNKNOWN','Manual review required; do not claim success.')],
    'expired_session': [('SESSION_EXPIRED','UNKNOWN','Session expiry is not a financing default.'),
                        ('REAUTHENTICATION_REQUIRED','UNKNOWN','Use existing signed lab renewal or disconnect.'),
                        ('SESSION_RENEWED','UNKNOWN','Authentication is not proof of physical device status.')],
    'release_unconfirmed': [('RELEASE_REQUESTED','UNKNOWN','Keep customer informed and escalate.'),
                            ('CONFIRMATION_MISSING','UNKNOWN','Do not claim permanent release; no new restrictions.')],
    'release_confirmed': [('RELEASE_REQUESTED','UNKNOWN','Await independent confirmation.'),
                          ('RELEASE_REPORTED','RELEASED','Synthetic terminal release only.'),
                          ('MANAGEMENT_ENDED','RELEASED','No subsequent management; revoke lab identity and sessions.')],
    'wrongful_restriction': [('DISPUTE_RECORDED','UNKNOWN','Prioritize restoration, independent support and human review.'),
                             ('RESTORATION_PENDING','UNKNOWN','Do not impose further restrictions.'),
                             ('RESTORATION_REPORTED','ACTIVE','Synthetic confirmation; review harm and remedy.')],
    'lost_key': [('KEY_UNAVAILABLE','UNKNOWN','No authentication bypass or automatic re-enrollment.'),
                 ('SUPPORT_OPEN','UNKNOWN','Revoke old lab enrollment through authorised support or reset local demo.'),
                 ('REVIEW_REQUIRED','UNKNOWN','No real device action or automatic recovery claimed.')],
}

def preview(scenario: Scenario):
    return {'scenario': scenario, 'mode':'SYNTHETIC_RECOVERY_ONLY', 'real_control':False,
            'network_calls':False, 'actual_device_status':None, 'support_case_created':False,
            'timeline':[{'step':i+1,'event':event,'synthetic_state':state,'guidance':guidance}
                        for i,(event,state,guidance) in enumerate(_CASES[scenario])]}
