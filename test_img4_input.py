import unittest

from img4_input import unwrap


def der(tag, payload):
    return bytes((tag, len(payload))) + payload


class Image4InputTests(unittest.TestCase):
    def test_nested_and_bare_payload(self):
        im4p = der(0x30, der(22, b"IM4P") + der(22, b"dcp2") +
                    der(22, b"1") + der(4, b"payload"))
        self.assertEqual(unwrap(im4p), b"payload")
        self.assertEqual(unwrap(der(0x30, der(22, b"IMG4") + im4p)), b"payload")

    def test_rejects_invalid_lengths(self):
        for data in (b"\x30\x80", b"\x30\x07\x16\x04IM4", b"\x30\x81"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                unwrap(data)
