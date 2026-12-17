"""Read-only research catalogue. No device targeting, credentials or live integration."""
from compatibility import FAMILIES
from oem_acceptance import acceptance_report

SOURCES = {
    'knox_start': 'https://docs.samsungknox.com/admin/knox-guard/get-started/get-started-with-knox-guard/',
    'knox_domains': 'https://docs.samsungknox.com/admin/knox-guard/get-started/tenant-domains/',
    'knox_support': 'https://docs.samsungknox.com/admin/fundamentals/kbas/kba-655-policy-update-on-knox-supported-versions/',
    'android_lock': 'https://developer.android.com/reference/android/devicelock/DeviceLockManager',
    'amapi_policy': 'https://developers.google.com/android/management/permissible-usage',
    'zero_touch_policy': 'https://developers.google.com/zero-touch/permissible-usage',
    'rbi_bank': 'https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665',
    'rbi_nbfc': 'https://rbi.org.in/Scripts/NotificationUser.aspx?Id=13672&Mode=0',
}


def report():
    families = sorted(set(FAMILIES.values()) | {'Other / unknown'})
    return {
        'mode': 'READ_ONLY_RESEARCH', 'reviewed_on': '2026-12-17',
        'live_integration': False, 'real_control': False, 'network_calls': False,
        'routes': [
            {'name': 'Samsung Knox Guard', 'finding': 'OFFICIAL_PROGRAM_IDENTIFIED', 'approval': 'NOT_VERIFIED', 'sources': ['knox_start', 'knox_support', 'knox_domains']},
            {'name': 'Android Device Lock', 'finding': 'SPECIAL_AUTHORIZATION_REQUIRED', 'approval': 'NOT_VERIFIED', 'sources': ['android_lock']},
            {'name': 'Android Management API', 'finding': 'FINANCING_USE_PROHIBITED', 'approval': 'NOT_APPLICABLE', 'sources': ['amapi_policy']},
            {'name': 'Android zero-touch', 'finding': 'FINANCING_USE_PROHIBITED', 'approval': 'NOT_APPLICABLE', 'sources': ['zero_touch_policy']},
        ],
        'families': [dict(family=f, finding='OFFICIAL_PROGRAM_IDENTIFIED' if f == 'Samsung' else 'NO_PROVIDER_VERIFIED', model_eligibility='UNVERIFIED', real_control=False) for f in families],
        'review_items': [dict(item=x, status='NOT_VERIFIED') for x in (
            'Written financing provider approval', 'Exact model, firmware and market eligibility',
            'Independent legal review of lender and contract', 'Informed customer disclosure',
            'Emergency and essential service access', 'Prompt restoration and dispute handling',
            'Permanent release after repayment', 'Data minimization and absence of surveillance',
            'Verified physical device acceptance', 'Independent security assessment')],
        'acceptance': acceptance_report(),
        'sources': dict(SOURCES),
        'note': 'Public documentation is not certification. No live credentials, personal data, or control operations are accepted by this report.',
    }
