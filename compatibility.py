"""Consent-based, self-reported lab metadata. Never authorizes device control."""
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

class DeviceProfile(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    manufacturer: str = Field(min_length=1, max_length=64, pattern=r'^[^\x00-\x1f\x7f]+$')
    brand: str = Field(min_length=1, max_length=64, pattern=r'^[^\x00-\x1f\x7f]+$')
    model: str = Field(min_length=1, max_length=96, pattern=r'^[^\x00-\x1f\x7f]+$')
    android_release: str = Field(min_length=1, max_length=32, pattern=r'^[^\x00-\x1f\x7f]+$')
    sdk: StrictInt = Field(ge=1, le=1000)
    device_lock_feature: StrictBool
    share_consent: StrictBool

# Family catalogue is informational, not a list of supported or approved models.
FAMILIES = {
    'samsung': 'Samsung', 'xiaomi': 'Xiaomi / Redmi / POCO', 'redmi': 'Xiaomi / Redmi / POCO',
    'poco': 'Xiaomi / Redmi / POCO', 'oppo': 'OPPO', 'vivo': 'Vivo / iQOO', 'iqoo': 'Vivo / iQOO',
    'realme': 'Realme', 'oneplus': 'OnePlus', 'motorola': 'Motorola', 'google': 'Google',
    'infinix': 'Infinix', 'tecno': 'TECNO', 'itel': 'itel', 'nothing': 'Nothing'
}

def assessment(profile=None):
    if profile is None:
        return dict(framework='NOT_REPORTED', eligibility='UNVERIFIED', real_control=False, source='NONE', family='Unknown')
    family = FAMILIES.get(profile['brand'].casefold(), FAMILIES.get(profile['manufacturer'].casefold(), 'Other / unknown'))
    flag = 'REPORTED_PRESENT' if profile['device_lock_feature'] else 'REPORTED_ABSENT'
    return dict(framework=flag, eligibility='UNVERIFIED', real_control=False, source='SELF_REPORTED', family=family)
