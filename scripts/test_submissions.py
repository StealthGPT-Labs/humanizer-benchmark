"""Exercise the intake with synthetic text only. No provider calls."""
import csv
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import submissions as sub
else:
    import submissions as sub


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.inputs = [
            dict(sample_id=f"sample_{i:03}", input_text=f'Private source "{i}"\nÉ.\n',
                 output_text=f'New version {i}, “quotes”\r\nTwo lines. ')
            for i in range(1, 51)
        ]
        self.sources = {p["sample_id"]: dict(sha256=sub.digest(p["input_text"].encode()), words="4")
                        for p in self.inputs}
        self.meta = dict(slug="sample-v1", name="Sample", website="https://example.org",
                         model="Model 1", settings="Default", run_date="2026-12-10")
        self.doc, self.raw = sub.prepare(self.meta, self.inputs, self.sources)
        self.template = sub.compact(self.doc)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        for key, value in (("ROOT", self.root), ("PRIVATE", self.root / "private"),
                           ("PUBLIC", self.root / "submissions" / sub.EDITION)):
            cm = patch.object(sub, key, value)
            cm.start()
            self.addCleanup(cm.stop)
        cm = patch.object(sub, "catalog", return_value=self.sources)
        cm.start()
        self.addCleanup(cm.stop)

    def test_public_and_private_files_round_trip(self):
        path = self.root / "input.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=sub.FIELDS)
            writer.writeheader()
            writer.writerows(self.inputs)
        with redirect_stdout(io.StringIO()):
            sub.pack(self.meta, path)
        public = sub.PUBLIC / "sample-v1.json"
        private = sub.PRIVATE / "sample-v1.json"
        self.assertEqual(private.read_bytes(), self.raw)
        self.assertNotIn(b"Private source", public.read_bytes())
        self.assertNotIn(b"New version", public.read_bytes())
        self.assertEqual(sub.check_public(public.read_bytes(), public.name), self.doc)
        records = sub.review(self.doc, private.read_bytes())
        self.assertEqual(len(records), 50)
        for original, saved in zip(self.inputs, records):
            self.assertEqual(saved["source_text"], original["input_text"])
            self.assertEqual(saved["output_text"], original["output_text"])
        with self.assertRaises(ValueError):
            sub.pack(self.meta, path)

    def test_tampering_and_unexpected_public_fields(self):
        for key, val in [("edition", "2026-11"), ("methodology_sha256", "1"*64),
                         ("quality_score", 100), ("slug", "../outside"),
                         ("settings", "api_key=sensitive"), ("name", "someone@example.org"),
                         ("website", "https://example.org/?token=foo")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                sub.validate_public({**self.doc, key: val}, self.sources)
        for key, val in [("input_text", "secret"), ("output_text", "secret"),
                         ("output_words", True), ("source_sha256", "f"*64),
                         ("sample_id", "sample_002"), ("output_sha256", "broken")]:
            doc = json.loads(self.template)
            doc["pairs"][0][key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                sub.validate_public(doc, self.sources)
        with self.assertRaises(ValueError):
            sub.check_public(self.template, "other.json")
        with self.assertRaises(ValueError):
            sub.check_public(b'{"slug":"other",' + self.template[1:], "sample-v1.json")
        with self.assertRaises(ValueError):
            sub.review(self.doc, self.raw + b"\n")
        doc = json.loads(self.template)
        doc["pairs"][0]["output_words"] += 1
        with self.assertRaises(ValueError):
            sub.review(doc, self.raw)

    def test_bad_text_or_coverage(self):
        for pairs in (self.inputs[:-1], self.inputs[::-1], self.inputs * 2):
            with self.assertRaises(ValueError):
                sub.prepare(self.meta, pairs, self.sources)
        for key, val in [("input_text", "changed"), ("output_text", "  "),
                         ("output_text", self.inputs[1]["input_text"]),
                         ("output_text", self.inputs[1]["output_text"]),
                         ("output_text", "x\0"), ("output_text", "é"*18000),
                         ("output_text", None), ("unexpected", "secret")]:
            pairs = [{**self.inputs[0], key: val}, *self.inputs[1:]]
            with self.subTest(key=key), self.assertRaises(ValueError):
                sub.prepare(self.meta, pairs, self.sources)

    def test_pr_scope_and_immutability(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.root).decode().strip()

        def commit():
            git("add", ".")
            git("-c", "user.name=Tester", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "commit", "-q", "-m", "test")
            return git("rev-parse", "HEAD")

        git("init", "-q")
        other = self.root / "other"
        other.write_text("original")
        base = commit()
        sub.PUBLIC.mkdir(parents=True)
        manifest = sub.PUBLIC / "sample-v1.json"
        manifest.write_bytes(self.template)
        head = commit()
        with redirect_stdout(io.StringIO()):
            sub.check_pr(base, head)
        other.write_text("changed")
        extra = commit()
        with self.assertRaises(ValueError):
            sub.check_pr(base, extra)
        manifest.write_bytes(self.template+b"\n")
        with self.assertRaises(ValueError):
            sub.check_pr(extra, commit())
        manifest.unlink()
        with self.assertRaises(ValueError):
            sub.check_pr(head, commit())
