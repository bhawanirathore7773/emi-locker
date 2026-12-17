"""Local debug-lab acceptance worksheet. No device or network commands.
Reports operator-entered evidence, never certifies a physical test independently.
"""
import argparse
import json
from pathlib import Path
import sys
import re

CHECKS = {
    'launch': 'App launches and clearly identifies itself as simulation only.',
    'camera_denial': 'Deny camera permission; app remains usable and paste is available.',
    'camera_scan': 'Scan a valid lab QR using the physical camera.',
    'invalid_qr': 'Invalid/non-local QR is rejected without enrollment.',
    'consent': 'Enrollment without consent is rejected.',
    'signed_enroll': 'With a fresh QR and consent, signed lab enrollment succeeds.',
    'replay': 'A used or expired QR is rejected.',
    'profile_opt_out': 'Optional compatibility sharing stays off unless selected.',
    'simulated_status': 'Refresh shows simulated status; normal OS access remains available.',
    'disconnect_network': 'Remove the temporary lab connection; refresh fails safely.',
    'reconnect_network': 'Restore the lab connection; refresh or renew succeeds.',
    'renew': 'Signed session renewal succeeds with the existing local key.',
    'rotate': 'Rotate when idle; app remains usable and can refresh.',
    'restart': 'Force-stop and relaunch; fresh enrollment is required.',
    'release': 'Simulated release invalidates credentials; no actual restriction exists.',
    'voluntary_disconnect': 'Disconnect clears local session and attempts revocation.',
    'uninstall': 'Normal Android uninstall works without special permissions.',
    'cleanup': 'Temporary port forward removed and dummy records cleaned up.'
}
STATUSES = {'NOT_RUN', 'PASS', 'FAIL', 'BLOCKED'}
BUILD_GATES = ('lint', 'debug_assembly', 'apk_signature')


def template():
    return {'schema': 1, 'mode': 'SIMULATION_ONLY', 'device_kind': 'UNKNOWN',
            'android_api': None, 'apk_sha256': None,
            'build': {key: 'NOT_RUN' for key in BUILD_GATES},
            'checks': {key: 'NOT_RUN' for key in CHECKS}}


def evaluate(report):
    if not isinstance(report, dict) or set(report) != set(template()):
        raise ValueError('Invalid report fields')
    if type(report['schema']) is not int or report['schema'] != 1 or report['mode'] != 'SIMULATION_ONLY':
        raise ValueError('Only the local simulation worksheet is supported')
    if report['device_kind'] not in ('UNKNOWN', 'EMULATOR', 'PHYSICAL'):
        raise ValueError('Unknown device kind')
    api = report['android_api']
    if api is not None and (type(api) is not int or not 24 <= api <= 100):
        raise ValueError('Invalid Android API level')
    digest = report['apk_sha256']
    if digest is not None and (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest)):
        raise ValueError('Invalid APK SHA-256')
    for key, expected in [('build', BUILD_GATES), ('checks', CHECKS)]:
        values = report[key]
        if not isinstance(values, dict) or set(values) != set(expected):
            raise ValueError('Missing or unexpected check IDs')
        if any(not isinstance(v, str) or v not in STATUSES for v in values.values()):
            raise ValueError('Invalid check result')
    build_ready = digest is not None and all(v == 'PASS' for v in report['build'].values())
    counts = {s: list(report['checks'].values()).count(s) for s in sorted(STATUSES)}
    all_pass = build_ready and api is not None and report['device_kind'] == 'PHYSICAL' and counts['PASS'] == len(CHECKS)
    return {'mode': 'SIMULATION_ONLY', 'evidence_type': 'OPERATOR_REPORTED_NOT_INDEPENDENTLY_VERIFIED',
            'build_reported_ready': build_ready, 'device_kind': report['device_kind'], 'counts': counts,
            'status': 'OPERATOR_REPORTED_COMPLETE' if all_pass else 'INCOMPLETE',
            'physical_test_independently_verified': False, 'real_device_control_verified': False,
            'production_ready': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--template', action='store_true')
    group.add_argument('--evaluate', type=Path)
    args = parser.parse_args()
    try:
        if args.template:
            print(json.dumps(template(), indent=2)); return 0
        result = evaluate(json.loads(args.evaluate.read_text(encoding='utf-8-sig')))
        print(json.dumps(result, indent=2))
        return 0 if result['status'] == 'OPERATOR_REPORTED_COMPLETE' else 2
    except (OSError, ValueError, TypeError) as exc:
        print(f'Invalid worksheet: {exc}', file=sys.stderr); return 1


if __name__ == '__main__':
    sys.exit(main())
