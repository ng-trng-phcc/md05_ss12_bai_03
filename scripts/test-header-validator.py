#!/usr/bin/env python3
"""Regression tests supplement, never replace, live response verification."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('verifier', Path(__file__).with_name('verify-security-headers.py'))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class ParserTest(unittest.TestCase):
    def check(self, lines):
        _, headers = v.parse('HTTP/1.1 200 OK\r\n' + '\r\n'.join(lines) + '\r\n\r\n')
        return all(x['verified'] for x in v.check_headers(headers).values())

    def lines(self):
        return [f'{k}: {x}' for k,x in v.REQUIRED.items()]

    def test_lowercase_names(self):
        self.assertTrue(self.check([f'{k.lower()}: {x}' for k,x in v.REQUIRED.items()]))

    def test_missing(self):
        self.assertFalse(self.check(self.lines()[:-1]))

    def test_wrong_frame_value(self):
        self.assertFalse(self.check(['X-Frame-Options: DENY'] + self.lines()[1:]))

    def test_conflict(self):
        self.assertFalse(self.check(self.lines() + ['x-frame-options: DENY']))

    def test_identical_duplicates_rejected(self):
        self.assertFalse(self.check(self.lines() + [self.lines()[0]]))

    def test_hsts_short_duration(self):
        self.assertFalse(self.check(self.lines()[:-1] + ['Strict-Transport-Security: max-age=3600; includeSubDomains']))

    def test_preload_not_substitute(self):
        self.assertFalse(self.check(self.lines()[:-1] + ['Strict-Transport-Security: max-age=31536000; preload']))

    def test_absent_baseline(self):
        _, headers = v.parse('HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n')
        self.assertTrue(all(x['verified'] for x in v.check_headers(headers, absent=True).values()))


if __name__ == '__main__':
    unittest.main(verbosity=2)
