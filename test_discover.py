import unittest
from unittest.mock import patch
from discover import candidates, eligible


class Discovery(unittest.TestCase):
    def test_quality(self):
        entries = {f"http://8.8.8.{i}:80" for i in range(1, 25)}
        self.assertTrue(eligible(entries, set()))
        self.assertFalse(eligible(entries, entries))
        self.assertFalse(eligible(entries | {"http://localhost:80"}, set()))
        self.assertFalse(eligible(entries | {"vless://demo"}, set()))

    @patch("discover.api")
    def test_tree(self, api):
        api.side_effect = [{"items": [{"full_name": "demo/public", "default_branch": "main"}]},
                           {"tree": [dict(path=p, type="blob", size=1024)
                                     for p in ["data/socks5.txt", "../http.txt", "private/all.txt"]]}]
        self.assertEqual(list(candidates()), [("socks5", "demo/public/main/data/socks5.txt")])
