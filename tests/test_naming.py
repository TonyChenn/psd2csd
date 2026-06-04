import unittest

from psd2csd.naming import NamingError, parse_layer_name


class ParseLayerNameTests(unittest.TestCase):
    def test_parses_supported_name(self) -> None:
        parsed = parse_layer_name("_@button_btnConfirm")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.node_type, "button")
        self.assertEqual(parsed.node_name, "btnConfirm")

    def test_ignores_non_export_name(self) -> None:
        self.assertIsNone(parse_layer_name("background"))

    def test_rejects_unsupported_type(self) -> None:
        with self.assertRaises(NamingError):
            parse_layer_name("_@label_title")


if __name__ == "__main__":
    unittest.main()
