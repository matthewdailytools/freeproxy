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
