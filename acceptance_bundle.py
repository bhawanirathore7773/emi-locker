"""Offline consistency check for a lab APK, CI report, and manual worksheet.
Does not install apps, contact a phone, or independently authenticate CI/signatures.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
from device_acceptance import template, evaluate

EXPECTED = {'application_id': 'com.emilocker.lab', 'debuggable': True,
            'min_sdk': 24, 'target_sdk': 35, 'signature_verified': True,
            'physical_testing': 'NOT_RUN', 'mode': 'SIMULATION_ONLY',
            'oem_authorization': 'NOT_VERIFIED'}
MAX_APK = 128 * 1024 * 1024


def check_pair(apk, evidence):
    if not isinstance(evidence, dict) or set(evidence) != set(EXPECTED) | {'sha256', 'bytes'}:
        raise ValueError('Unexpected build evidence fields')
    for key, value in EXPECTED.items():
        if type(evidence[key]) is not type(value) or evidence[key] != value:
            raise ValueError('Unexpected build evidence value: ' + key)
    digest = evidence['sha256']
    if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Invalid evidence digest')
    size = evidence['bytes']
    if type(size) is not int or not 0 < size <= MAX_APK or apk.stat().st_size != size:
        raise ValueError('APK size mismatch or exceeds lab limit')
    with apk.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        if actual != digest:
            raise ValueError('APK SHA-256 mismatch')
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or not {'AndroidManifest.xml', 'classes.dex'} <= set(names):
                raise ValueError('Unexpected APK archive entries')
    return digest


def prepare(apk, evidence):
    result = template()
    result['apk_sha256'] = check_pair(apk, evidence)
    return result


def assess(apk, evidence, worksheet):
    digest = check_pair(apk, evidence)
    result = evaluate(worksheet)
    if worksheet['apk_sha256'] != digest:
        raise ValueError('Worksheet references a different APK')
    return {**result, 'apk_report_consistent': True,
            'ci_origin_independently_verified': False,
            'apk_signature_independently_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apk', required=True, type=Path)
    parser.add_argument('--evidence', required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare', type=Path, help='Create a new NOT_RUN worksheet without overwriting files')
    group.add_argument('--evaluate', type=Path)
    args = parser.parse_args()
    try:
        evidence = json.loads(args.evidence.read_text(encoding='utf-8-sig'))
        if args.prepare:
            report = prepare(args.apk, evidence)
            with args.prepare.open('x', encoding='utf-8') as stream:
                json.dump(report, stream, indent=2)
                stream.write('\n')
            print('Worksheet created; build and physical checks remain NOT_RUN.')
            return 0
        result = assess(args.apk, evidence, json.loads(args.evaluate.read_text(encoding='utf-8-sig')))
        print(json.dumps(result, indent=2))
        return 0 if result['status'] == 'OPERATOR_REPORTED_COMPLETE' else 2
    except (OSError, ValueError, TypeError, zipfile.BadZipFile) as exc:
        print(f'Acceptance input rejected: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
