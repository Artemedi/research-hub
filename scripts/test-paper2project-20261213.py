"""Negative controls use in-memory copies of the dated receipts."""
import json
import runpy
import unittest
from pathlib import Path

audit = runpy.run_path(str(Path(__file__).with_name('check-paper2project-20261213.py')))


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        path = audit['ROOT'] / 'data/results/kvset/2026-12-13-paper2project.json'
        self.doc = json.loads(path.read_text())
        self.run = self.doc['experiments'][0]['runs'][0]

    def reject(self):
        with self.assertRaises(ValueError):
            audit['receipt']('kvset', self.doc)

    def test_prefix_diverges_from_total(self):
        self.run['arms']['candidate']['result_json']['results'][0]['prefix_hit_pages'] = 1
        self.reject()

    def test_missing_check(self):
        self.run['checks'].pop()
        self.reject()

    def test_changed_digest(self):
        self.run['arms']['baseline']['result_sha256'] = '0' * 64
        self.reject()

    def test_weakened_guard(self):
        self.run['benefit']['guards'][0]['value'] = 5
        self.reject()

    def test_false_delta(self):
        self.run['benefit']['delta'] = 3
        self.reject()


if __name__ == '__main__':
    unittest.main()
