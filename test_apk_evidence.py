import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import apk_evidence as e

VALID = "package: name='com.emilocker.lab' versionCode='5'\nsdkVersion:'24'\ntargetSdkVersion:'35'\napplication-debuggable\n"

class EvidenceTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(e.validate_badging(VALID), 'com.emilocker.lab')
    def test_wrong_package(self):
        with self.assertRaises(ValueError):
            e.validate_badging(VALID.replace('com.emilocker.lab', 'other.app'))
    def test_not_debug(self):
        with self.assertRaises(ValueError):
            e.validate_badging(VALID.replace('application-debuggable', ''))
    def test_wrong_sdk(self):
        for field in ('24', '35'):
            with self.assertRaises(ValueError):
                e.validate_badging(VALID.replace(field, '33'))
    def test_stale_evidence_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp)/'report.json'
            report.write_text('stale')
            with patch.object(e, 'REPORT', report), patch.object(e.build, 'preflight', return_value=({'sdk':{'ok':False}},None,None,{})):
                self.assertEqual(e.main(), 2)
                self.assertFalse(report.exists())
    def test_signature_failure_no_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp)/'report.json'
            with patch.object(e, 'REPORT', report), patch.object(e.build, 'preflight', return_value=({'sdk':{'ok':True}},'gradle','signer',{})), patch.object(e.build, 'verify_debug_apk', side_effect=RuntimeError('invalid signature')):
                self.assertEqual(e.main(), 1)
                self.assertFalse(report.exists())
