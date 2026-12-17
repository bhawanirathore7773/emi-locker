import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import release_readiness as release


class ReleaseReadinessTests(unittest.TestCase):
    def sample(self, ready=False):
        with patch('release_readiness.preflight', return_value=({'jdk17': {'ok': ready, 'detail': 'fixture'}}, None, None, {})):
            return release.report()

    def test_missing_tools_blocked(self):
        self.assertEqual(self.sample()['local_build_environment'], 'BLOCKED')

    def test_tools_ready_does_not_verify_apk(self):
        data = self.sample(True)
        self.assertEqual(data['local_build_environment'], 'TOOLS_REPORTED_READY')
        self.assertFalse(data['apk_verified'])
        self.assertFalse(data['production_ready'])

    def test_no_control_or_deployment(self):
        for ready in (True, False):
            data = self.sample(ready)
            self.assertFalse(data['real_device_control'])
            self.assertFalse(data['deployment_authorized'])
            self.assertEqual(data['decision'], 'PRODUCTION_BLOCKED')

    def test_all_external_gates_unverified(self):
        data = self.sample(True)
        self.assertEqual(data['required_gate_count'], 9)
        self.assertEqual(data['verified_gate_count'], 0)
        self.assertEqual(len({g['id'] for g in data['gates']}), 9)
        self.assertTrue(all(g['status'] == 'NOT_VERIFIED' for g in data['gates']))

    def test_no_physical_or_oem_evidence(self):
        data = self.sample()
        self.assertEqual(data['physical_worksheet']['counts']['NOT_RUN'], 18)
        self.assertFalse(data['physical_worksheet']['physical_test_independently_verified'])
        self.assertEqual(data['oem_verified_count'], 0)

    def test_cli_fails_closed(self):
        with patch('release_readiness.report', return_value=self.sample(True)), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(release.main(), 2)
        self.assertFalse(json.loads(out.getvalue())['production_ready'])
