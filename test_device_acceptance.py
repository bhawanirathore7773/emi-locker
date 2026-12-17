import unittest
from device_acceptance import template, evaluate, CHECKS


class DeviceAcceptanceTests(unittest.TestCase):
    def full(self):
        report = template()
        report.update(device_kind='PHYSICAL', android_api=35, apk_sha256='a'*64)
        for group in ('checks', 'build'):
            report[group] = dict.fromkeys(report[group], 'PASS')
        return report

    def test_default_pending(self):
        result = evaluate(template())
        self.assertEqual(result['counts']['NOT_RUN'], len(CHECKS))
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertFalse(result['build_reported_ready'])

    def test_complete_is_only_self_reported(self):
        result = evaluate(self.full())
        self.assertEqual(result['status'], 'OPERATOR_REPORTED_COMPLETE')
        for key in ('physical_test_independently_verified', 'real_device_control_verified', 'production_ready'):
            self.assertFalse(result[key])

    def test_emulator_does_not_count_as_physical(self):
        report = self.full(); report['device_kind'] = 'EMULATOR'
        self.assertEqual(evaluate(report)['status'], 'INCOMPLETE')

    def test_build_gate(self):
        report = self.full(); report['build']['lint'] = 'FAIL'
        self.assertEqual(evaluate(report)['status'], 'INCOMPLETE')

    def test_failed_check(self):
        report = self.full(); report['checks']['camera_scan'] = 'FAIL'
        self.assertEqual(evaluate(report)['status'], 'INCOMPLETE')

    def test_missing_digest(self):
        report = self.full(); report['apk_sha256'] = None
        self.assertFalse(evaluate(report)['build_reported_ready'])

    def test_missing_api(self):
        report = self.full(); report['android_api'] = None
        self.assertEqual(evaluate(report)['status'], 'INCOMPLETE')

    def test_invalid_digest(self):
        report = self.full(); report['apk_sha256'] = 'not-a-digest'
        with self.assertRaises(ValueError): evaluate(report)

    def test_missing_check(self):
        report = self.full(); del report['checks']['uninstall']
        with self.assertRaises(ValueError): evaluate(report)

    def test_extra_private_fields_rejected(self):
        report = self.full(); report['serial'] = 'not-collected'
        with self.assertRaises(ValueError): evaluate(report)

    def test_invalid_status(self):
        report = self.full(); report['checks']['camera_scan'] = 'MAYBE'
        with self.assertRaises(ValueError): evaluate(report)

    def test_live_mode_rejected(self):
        report = self.full(); report['mode'] = 'LIVE'
        with self.assertRaises(ValueError): evaluate(report)
