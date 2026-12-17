"""Build harness tests; fake SDK files never count as an actual Android build."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
import android_build as b


class BuildHarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.sdk = self.root / 'sdk'
        self.jdk = self.root / 'jdk'
        for file in ('jdk/bin/java', 'jdk/bin/javac', 'sdk/platforms/android-35/android.jar',
                     'sdk/build-tools/34.0.0/apksigner', 'sdk/build-tools/34.0.0/aapt2', 'sdk/platform-tools/adb'):
            p = self.root / file
            p.parent.mkdir(parents=True, exist_ok=True)
            p.touch()
        self.env = {'JAVA_HOME':str(self.jdk), 'ANDROID_HOME':str(self.sdk), 'PATH':''}

    def checks(self, java='17', gradle='8.9'):
        with patch.object(b, 'ANDROID', self.root), patch.object(b.shutil, 'which', return_value='gradle'), patch.object(b, 'output', side_effect=[f'openjdk version "{java}.0.1"',f'\nGradle {gradle}\n']):
            return b.preflight(self.env)[0]

    def test_valid_fixture(self):
        self.assertTrue(all(x['ok'] for x in self.checks().values()))

    def test_wrong_versions(self):
        checks = self.checks('21','8.8')
        self.assertFalse(checks['jdk17']['ok'])
        self.assertFalse(checks['gradle89']['ok'])

    def test_missing_tools(self):
        (self.sdk/'platforms/android-35/android.jar').unlink()
        (self.sdk/'build-tools/34.0.0/apksigner').unlink()
        checks = self.checks()
        self.assertFalse(checks['platform35']['ok'])
        self.assertFalse(checks['build_tools']['ok'])

    def test_conflicting_sdk(self):
        self.env['ANDROID_SDK_ROOT'] = str(self.root/'other')
        self.assertFalse(self.checks()['sdk_environment']['ok'])

    def test_local_properties_conflict(self):
        (self.root/'local.properties').touch()
        self.assertFalse(self.checks()['sdk_environment']['ok'])

    def test_missing_apk(self):
        with self.assertRaises(RuntimeError):
            b.verify_debug_apk(self.root/'missing.apk', 'signer', {})

    def test_incomplete_apk(self):
        p = self.root/'test.apk'
        with zipfile.ZipFile(p,'w') as archive:
            archive.writestr('AndroidManifest.xml','fixture')
        with self.assertRaises(RuntimeError):
            b.verify_debug_apk(p,'signer',{})

    def test_signer_required(self):
        p = self.root/'test.apk'
        with zipfile.ZipFile(p,'w') as archive:
            archive.writestr('AndroidManifest.xml','fixture')
            archive.writestr('classes.dex','fixture')
        with patch.object(b,'output',return_value='fixture result') as verify:
            self.assertEqual(b.verify_debug_apk(p,'signer',{}),'fixture result')
            verify.assert_called_once_with(['signer','verify','--verbose',str(p)],env={})

    def test_build_blocked_on_failed_preflight(self):
        with patch.object(b,'preflight',return_value=({'jdk17':{'ok':False,'detail':'missing'}},None,None,{})), patch.object(b.subprocess,'run') as run, patch('sys.argv',['android_build.py','--build']), patch('builtins.print'):
            self.assertEqual(b.main(),2)
            run.assert_not_called()
