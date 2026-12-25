import unittest

from scripts.diagnostico import DiagnosticError, select_target


class TargetSelectionTests(unittest.TestCase):
    def test_rejects_without_authorized_usb(self):
        for listing in (
            "List of devices attached\n",
            "List of devices attached\nabc device model:M8_4G product:foo transport_id:1\n",
            "List of devices attached\nabc device model:Other product:foo usb:1-1 transport_id:1\n",
        ):
            with self.subTest(listing=listing), self.assertRaises(DiagnosticError):
                select_target(listing)

    def test_requires_explicit_transport_id_when_multiple_authorized(self):
        listing = (
            "List of devices attached\n"
            "private-one device model:M8_4G product:foo usb:1-1 transport_id:7\n"
            "private-two device model:M8_4G product:foo usb:1-2 transport_id:8\n"
        )
        with self.assertRaises(DiagnosticError):
            select_target(listing)
        self.assertEqual(select_target(listing, "8"), "8")

    def test_rejects_wrong_selected_model_and_accepts_single_usb_without_leaking(self):
        wrong = "List of devices attached\nsecret-serial device model:Other usb:1-1 transport_id:4\n"
        with self.assertRaises(DiagnosticError) as error:
            select_target(wrong)
        self.assertNotIn("secret-serial", str(error.exception))

        valid = "List of devices attached\nsecret-serial device model:M8_4G usb:1-1 transport_id:5\n"
        self.assertEqual(select_target(valid), "5")
        self.assertNotIn("secret-serial", repr(select_target(valid)))


if __name__ == "__main__":
    unittest.main()
