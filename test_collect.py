import unittest
from unittest.mock import patch
from subprocess import CompletedProcess, TimeoutExpired
from collect import normalize, probe


class Checks(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(normalize("8.8.8.8:080"), "http://8.8.8.8:80")
        for value in ("127.0.0.1:80", "169.254.169.254:80", "10.0.0.1:80",
                      "224.0.0.1:80", "example.com:80", "8.8.8.8:65536", "user@8.8.8.8:80"):
            self.assertIsNone(normalize(value))

    @patch("collect.subprocess.run")
    def test_probe(self, run):
        proxy = normalize("socks5://8.8.8.8:1080")
        body = b"<title>Example Domain</title>"
        for code, output in [(60, body+b"200"), (0, body+b"302"), (0, b"wrong200")]:
            run.return_value = CompletedProcess([], code, output)
            self.assertIsNone(probe(proxy))
        run.return_value = CompletedProcess([], 0, body+b"200")
        self.assertEqual(probe(proxy)["proxy"], proxy)
        run.side_effect = TimeoutExpired("curl", 10)
        self.assertIsNone(probe(proxy))

    def test_subscriptions(self):
        from collect import parse_feed
        import base64
        raw = b"vless://demo#test name\nss://demo\nTuic://demo\ncustom+udp://demo\nss://demo\n127.0.0.1:80"
        expected = {"vless://demo#test name", "ss://demo", "tuic://demo", "custom+udp://demo"}
        self.assertEqual(parse_feed(raw), expected)
        self.assertEqual(parse_feed(base64.b64encode(raw)), expected)
        self.assertIsNone(normalize("vless://demo"))
        self.assertEqual(normalize("https://8.8.8.8:443"), "https://8.8.8.8:443")

    def test_groups(self):
        import tempfile
        from pathlib import Path
        from collect import save_group
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)
            self.assertEqual(save_group(out, "untested", {"ss://demo"}), {"ss": 1})
            save_group(out, "untested", set())
            self.assertFalse((out/"untested/protocol-ss.txt").exists())
            self.assertEqual((out/"untested/all.txt").read_text(), "")

    def test_source_types(self):
        from collect import parse_feed, SOURCES
        self.assertEqual(len(SOURCES), len({name for kind, name, path in SOURCES}))
        self.assertEqual(parse_feed(b"8.8.8.8:1080", "socks4"), {"socks4://8.8.8.8:1080"})
        self.assertFalse(parse_feed(b"https://example.com/news"))
