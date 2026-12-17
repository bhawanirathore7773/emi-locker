import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from acceptance_bundle import EXPECTED, check_pair, prepare, assess

class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.apk = Path(self.tmp.name)/'fixture.apk'
        with zipfile.ZipFile(self.apk, 'w') as z:
            z.writestr('AndroidManifest.xml', 'synthetic')
            z.writestr('classes.dex', 'synthetic')
        self.evidence = {**EXPECTED, 'sha256': hashlib.sha256(self.apk.read_bytes()).hexdigest(), 'bytes': self.apk.stat().st_size}
    def test_prepare_not_run(self):
        w = prepare(self.apk, self.evidence)
        self.assertEqual(w['apk_sha256'], self.evidence['sha256'])
        self.assertEqual(set(w['build'].values()) | set(w['checks'].values()), {'NOT_RUN'})
    def test_digest_mismatch(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'sha256':'a'*64})
    def test_size_mismatch(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'bytes':1})
    def test_wrong_mode(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'mode':'LIVE'})
    def test_wrong_package(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'application_id':'other'})
    def test_signature_not_reported(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'signature_verified':False})
    def test_extra_fields(self):
        with self.assertRaises(ValueError): check_pair(self.apk, {**self.evidence, 'serial':'private'})
    def test_worksheet_mismatch(self):
        w = prepare(self.apk, self.evidence); w['apk_sha256']='b'*64
        with self.assertRaises(ValueError): assess(self.apk, self.evidence, w)
    def test_complete_never_certifies(self):
        w = prepare(self.apk, self.evidence); w.update(device_kind='PHYSICAL', android_api=35)
        for group in ('build','checks'): w[group] = dict.fromkeys(w[group], 'PASS')
        r = assess(self.apk, self.evidence, w)
        self.assertEqual(r['status'], 'OPERATOR_REPORTED_COMPLETE')
        for key in ('ci_origin_independently_verified','apk_signature_independently_verified','physical_test_independently_verified','production_ready','real_device_control_verified'):
            self.assertFalse(r[key])
    def test_unfinished(self):
        w = prepare(self.apk, self.evidence)
        self.assertEqual(assess(self.apk,self.evidence,w)['status'],'INCOMPLETE')
    def test_malformed_archive(self):
        self.apk.write_bytes(b'not zip')
        e = {**self.evidence,'sha256':hashlib.sha256(self.apk.read_bytes()).hexdigest(),'bytes':self.apk.stat().st_size}
        with self.assertRaises(zipfile.BadZipFile): check_pair(self.apk,e)
