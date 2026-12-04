"""Reject tampering even when an attacker regenerates the public manifest."""
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.verify_ink_report import verify_report

SOURCE = Path(__file__).resolve().parents[1] / 'reports/2026-12-04-ink-comparison'


def rehash(root):
    path = root / 'manifest.json'
    manifest = json.loads(path.read_text())
    files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(root.rglob('*')) if p.is_file() and p.name != 'manifest.json'}
    manifest['files'] = files
    manifest['file_tree_sha256'] = hashlib.sha256(''.join(f'{k}\0{v}\n' for k,v in sorted(files.items())).encode()).hexdigest()
    path.write_text(json.dumps(manifest))


class InkReportVerificationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'report'
        shutil.copytree(SOURCE, self.root)

    def test_complete_report(self):
        result = verify_report(self.root)
        self.assertEqual((result['outputs'], result['humanizers'], result['detector_scores']), (900, 18, 4500))

    def test_baseline_byte_change_rejected_after_rehash(self):
        path = self.root / 'data/scores.csv'
        content = path.read_bytes()
        path.write_bytes(content.replace(b'sample_001,bypassgpt', b'sample_001,bypassgpX', 1))
        rehash(self.root)
        with self.assertRaisesRegex(ValueError, 'Previous 850 score rows changed'):
            verify_report(self.root)

    def test_new_score_arithmetic_change_rejected_after_rehash(self):
        path = self.root / 'data/scores.csv'
        baseline = path.read_bytes()[:349098]
        with path.open(newline='') as f:
            reader = csv.DictReader(f)
            fields, rows = reader.fieldnames, list(reader)
        ink = rows[850:]
        ink[0]['weighted_bypass_score'] = '100'
        import io
        tail = io.StringIO(newline='')
        writer = csv.DictWriter(tail, fieldnames=fields)
        writer.writerows(ink)
        path.write_bytes(baseline + tail.getvalue().encode())
        rehash(self.root)
        with self.assertRaisesRegex(ValueError, 'weighted bypass score'):
            verify_report(self.root)

    def test_private_text_field_rejected_after_rehash(self):
        path = self.root / 'data/provenance.json'
        value = json.loads(path.read_text())
        value['output_text'] = 'must remain private'
        path.write_text(json.dumps(value))
        rehash(self.root)
        with self.assertRaisesRegex(ValueError, 'private field output_text'):
            verify_report(self.root)

    def test_summary_dimension_change_rejected_after_rehash(self):
        path = self.root / 'data/summary.json'
        value = json.loads(path.read_text())
        next(r for r in value['results'] if r['id'] == 'ink')['quality_metrics']['readability'] = 100
        path.write_text(json.dumps(value))
        rehash(self.root)
        with self.assertRaisesRegex(ValueError, 'ink: readability mean'):
            verify_report(self.root)

    def test_extra_file_rejected_after_rehash(self):
        (self.root / 'raw-response.json').write_text('{}')
        rehash(self.root)
        with self.assertRaisesRegex(ValueError, 'file set'):
            verify_report(self.root)


if __name__ == '__main__':
    unittest.main()
