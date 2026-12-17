"""Read-only acceptance worksheet. Cannot authorize, enroll or control a phone."""

CHECKS = (
    ('provider_approval', 'Written approval for financing use in the intended market'),
    ('model_coverage', 'Exact model, firmware and market independently reviewed'),
    ('enrollment_route', 'Provider confirms the permitted enrollment method'),
    ('lender_review', 'Independent lender and contract compliance review'),
    ('consent', 'Informed, documented customer disclosure and consent'),
    ('essential_access', 'Essential and emergency access verified on test hardware'),
    ('restoration', 'Prompt restoration and accessible dispute support verified'),
    ('release', 'Permanent release and removal of management verified'),
    ('privacy', 'Data minimization and no personal surveillance verified'),
    ('device_acceptance', 'Physical Android acceptance and independent security review'),
)


def acceptance_report():
    return {
        'mode': 'READ_ONLY_ACCEPTANCE_WORKSHEET',
        'decision': 'BLOCKED_UNVERIFIED',
        'production_ready': False,
        'real_control': False,
        'live_provider': False,
        'verified_count': 0,
        'required_count': len(CHECKS),
        'enrollment': {
            'current_lab_qr': 'APPLICATION_ONLY',
            'oem_enrollment': 'NOT_VERIFIED',
            'enterprise_financing_route': 'PROHIBITED_BY_PROVIDER_POLICY',
        },
        'checks': [dict(id=key, requirement=text, status='NOT_VERIFIED') for key, text in CHECKS],
        'note': 'Worksheet only. Public documentation and local simulations do not establish approval. No evidence uploads, credentials or personal data accepted.',
    }
