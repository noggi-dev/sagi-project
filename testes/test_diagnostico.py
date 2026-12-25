import unittest
from unittest.mock import patch

from scripts.diagnostico import DiagnosticError, collect_report, render_report, select_target


class TargetSelectionTests(unittest.TestCase):
    def test_rejects_without_authorized_usb(self):
        for listing in (
            "List of devices attached\n",
            "abc device model:M8_4G product:foo transport_id:1\n",
            "abc device model:Other usb:1-1 transport_id:1\n",
        ):
            with self.subTest(listing=listing), self.assertRaises(DiagnosticError):
                select_target(listing)

    def test_requires_explicit_transport_id_when_multiple_authorized(self):
        listing = (
            "private-one device model:M8_4G usb:1-1 transport_id:7\n"
            "private-two device model:M8_4G usb:1-2 transport_id:8\n"
        )
        with self.assertRaises(DiagnosticError):
            select_target(listing)
        self.assertEqual(select_target(listing, "8"), "8")

    def test_rejects_wrong_model_and_does_not_leak_serial(self):
        listing = "secret-serial device model:Other usb:1-1 transport_id:4\n"
        with self.assertRaises(DiagnosticError) as error:
            select_target(listing)
        self.assertNotIn("secret-serial", str(error.exception))


class LiveReportParsingTests(unittest.TestCase):
    def test_synthetic_changed_values_multiple_packages_and_private_data(self):
        calls = []
        outputs = iter([
            "Multilaser", "M8_4G", "MT6762", "arm64-v8a,armeabi-v7a,armeabi",
            "13", "2026-11-05", "true", "4.19.191 aarch64",
            "MemTotal: 1234567 kB\nMemAvailable: 765432 kB\nprivate field: DO_NOT_PRINT\n",
            "Filesystem 1024-blocks Used Available Capacity Mounted on\n"
            "/dev/block/vda 8765432 111111 7654321 2% /data\n",
            "secret battery dump\nlevel: 73\ntemperature: 412\nstatus: 2\nUSB powered: true\n"
            "health: private health\n",
            "secret idle dump\nmLightEnabled=true\nmDeepEnabled=false\nmState=ACTIVE\n"
            "mScreenOn=private\n",
            "1\n", "package:com.termux\npackage:com.termux.boot\n"
            "package:com.other.private\n",
        ])

        def fake_adb(*args):
            calls.append(args)
            return next(outputs)

        with patch("scripts.diagnostico.adb", side_effect=fake_adb):
            report = collect_report(target="12", devices_listing="already listed")
        output = render_report(report)
        for expected in ("mt6762", "1234567", "8765432", "73%", "41,2 °c",
                         "termux installed", "termux:boot installed"):
            self.assertIn(expected, output.lower())
        for private in ("secret", "private field", "private health", "mscreenon", "com.other.private"):
            self.assertNotIn(private, output.lower())
        self.assertEqual(calls[0], ("-t", "12", "shell", "getprop", "ro.product.manufacturer"))
        self.assertTrue(all(call[:2] == ("-t", "12") for call in calls))
        self.assertEqual(calls[1:9], [
            ("-t", "12", "shell", "getprop", "ro.product.model"),
            ("-t", "12", "shell", "getprop", "ro.soc.model"),
            ("-t", "12", "shell", "getprop", "ro.product.cpu.abilist"),
            ("-t", "12", "shell", "getprop", "ro.build.version.release"),
            ("-t", "12", "shell", "getprop", "ro.build.version.security_patch"),
            ("-t", "12", "shell", "getprop", "ro.config.low_ram"),
            ("-t", "12", "shell", "uname", "-rm"),
            ("-t", "12", "shell", "grep", "-E", "'MemTotal|MemAvailable'", "/proc/meminfo"),
        ])
        self.assertEqual(calls[-1], ("-t", "12", "shell", "pm", "list", "packages", "com.termux"))

    def test_missing_data_is_unavailable(self):
        outputs = iter(["", "M8_4G", "", "", "", "", "", "", "", "", "", "", "", ""])
        with patch("scripts.diagnostico.adb", side_effect=lambda *args: next(outputs)):
            report = collect_report(target="9", devices_listing="provided")
        self.assertIn("indisponível", render_report(report))


if __name__ == "__main__":
    unittest.main()
