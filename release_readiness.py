"""Read-only release inventory for the synthetic local lab. Never authorizes deployment."""
import json
from pathlib import Path
from android_build import preflight
from device_acceptance import template, evaluate
from oem_acceptance import acceptance_report

ROOT = Path(__file__).resolve().parent

# No imported assertions or user-entered evidence can grant production acceptance.
EXTERNAL_GATES = (
    ('apk', 'Successful Android lint, debug compilation and independent APK verification'),
    ('physical', 'Physical Android acceptance with verified build and test evidence'),
    ('oem', 'Written financing provider authorization and model-specific acceptance'),
    ('payment', 'Authorized live gateway and verified customer identity mapping'),
    ('database', 'Production PostgreSQL migration, isolation and recovery rehearsal'),
    ('transport', 'Production TLS, identity provider, MFA and secret management'),
    ('backup', 'Encrypted backups, retention and tested disaster recovery'),
    ('dependencies', 'Current Python and Android dependency vulnerability review'),
    ('compliance', 'Independent security, privacy and applicable lender compliance review'),
)


def report():
    checks, _, _, _ = preflight()
    ready = all(item['ok'] for item in checks.values())
    physical = evaluate(template())
    oem = acceptance_report()
    return {
        'mode': 'SIMULATION_ONLY',
        'decision': 'PRODUCTION_BLOCKED',
        'production_ready': False,
        'real_device_control': False,
        'deployment_authorized': False,
        'local_build_environment': 'TOOLS_REPORTED_READY' if ready else 'BLOCKED',
        'build_checks': checks,
        'apk_verified': False,
        'physical_worksheet': physical,
        'oem_verified_count': oem['verified_count'],
        'gates': [{'id': k, 'requirement': description, 'status': 'NOT_VERIFIED'} for k, description in EXTERNAL_GATES],
        'required_gate_count': len(EXTERNAL_GATES),
        'verified_gate_count': 0,
        'next_action': 'Run debug APK build in the documented environment; obtain actual build evidence and test only on authorized lab hardware.',
        'note': 'Environment readiness is not APK verification. Local test results and worksheets do not grant production approval. No customer data or credentials accepted.',
    }


def main():
    print(json.dumps(report(), indent=2))
    return 2  # A production gate is always blocked in this lab.


if __name__ == '__main__':
    raise SystemExit(main())
