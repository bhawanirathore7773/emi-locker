"""Verify a built simulation-only debug APK and generate evidence. No install or deploy."""
import hashlib
import json
import re
import sys
from pathlib import Path
import android_build as build

ROOT = Path(__file__).resolve().parent
APK = ROOT / 'android/app/build/outputs/apk/debug/app-debug.apk'
REPORT = ROOT / 'android-build-evidence.json'


def validate_badging(badging):
    match = re.search(r"^package: name='([^']+)'", badging, re.M)
    if not match or match.group(1) != 'com.emilocker.lab':
        raise ValueError('Unexpected application ID')
    if 'application-debuggable' not in badging.splitlines():
        raise ValueError('APK is not marked debuggable')
    for field, expected in [('sdkVersion', '24'), ('targetSdkVersion', '35')]:
        if not re.search(rf"^{field}:'{expected}'$", badging, re.M):
            raise ValueError(f'Unexpected {field}')
    return match.group(1)


def main():
    REPORT.unlink(missing_ok=True)
    checks, _, signer, env = build.preflight()
    if not all(item['ok'] for item in checks.values()):
        print('Build environment not ready; no evidence produced.', file=sys.stderr)
        return 2
    try:
        build.verify_debug_apk(APK, signer, env)
        aapt = build.executable_in(Path(signer).parent, 'aapt2')
        package = validate_badging(build.output([aapt, 'dump', 'badging', str(APK)], env=env))
        digest = hashlib.sha256(APK.read_bytes()).hexdigest()
        report = {'application_id': package, 'debuggable': True, 'min_sdk': 24, 'target_sdk': 35,
                  'sha256': digest, 'bytes': APK.stat().st_size, 'signature_verified': True,
                  'physical_testing': 'NOT_RUN', 'mode': 'SIMULATION_ONLY', 'oem_authorization': 'NOT_VERIFIED'}
        REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report, indent=2))
        return 0
    except Exception as exc:
        print(f'APK evidence verification failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
