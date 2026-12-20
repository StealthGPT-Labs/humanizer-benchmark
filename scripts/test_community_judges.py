"""Offline checks using invented pairs, test-only credentials, and a mock transport."""
import csv
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

if __package__:
    from . import community_judges as client
else:
    import community_judges as client

sub = client.sub
scoring = client.scoring


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


class CommunityJudges(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.private = root / "private"
        self.private.mkdir()
        self.completed, self.csv = root / "completed.csv", self.private / "scores.csv"
        self.pairs = [dict(sample_id=f"sample_{n:03}", input_text=f"Private source {n} \nÉ.",
                           output_text=f"Private rewrite {n}\nTwo lines.") for n in range(1, 51)]
        sources = {p["sample_id"]: dict(sha256=sub.digest(p["input_text"].encode()), words="4")
                   for p in self.pairs}
        self.rows = [
            {**dict.fromkeys(scoring.evidence_columns(), ""), "sample_id": p["sample_id"],
             "source_sha256": sources[p["sample_id"]]["sha256"], "output_sha256": sub.digest(p["output_text"].encode()),
             "pangram_returned_model": "4.1"}
            for p in self.pairs
        ]
        write_csv(self.completed, self.pairs)
        write_csv(self.csv, self.rows)
        self.log = io.StringIO()
        self.transport = Mock()
        for cm in (patch.object(sub, "PRIVATE", self.private), patch.object(sub, "catalog", return_value=sources),
                   patch.object(client.http.client, "HTTPSConnection", self.transport),
                   patch.dict(os.environ, {"OPENROUTER_API_KEY": "mock-secret"}),
                   redirect_stdout(self.log), redirect_stderr(self.log)):
            cm.__enter__()
            self.addCleanup(cm.__exit__, None, None, None)
        self.args = [str(self.completed)]
        rules = scoring._reference()[0]
        self.models = rules["quality_models"]
        self.grades = {key: 100 for key in rules["quality_weights_percent"]}

    def answer(self, judge, *, status=200, grades=None, model=None):
        result = Mock(status=status)
        result.read.return_value = sub.compact({
            "model": model or self.models[judge - 1]["id"],
            "choices": [{"finish_reason": "stop",
                         "message": {"role": "assistant", "content": json.dumps(grades or self.grades)}}],
        })
        return result

    def test_dry_run_limit_and_key(self):
        before = self.csv.read_bytes()
        with patch.dict(os.environ, {}, clear=True):
            client.main(self.args)
            for extra in (["--limit", "3"], ["--run"], ["--run", "--limit", "0"],
                          ["--run", "--limit", "151"]):
                with self.assertRaises(SystemExit):
                    client.main(self.args + extra)
            with self.assertRaises(ValueError):
                client.main(self.args + ["--run", "--limit", "1"])
        self.transport.assert_not_called()
        self.assertEqual(before, self.csv.read_bytes())

    def test_blind_requests_stop_at_limit_and_resume_missing_only(self):
        conn = self.transport.return_value
        conn.getresponse.side_effect = [self.answer(i) for i in (1, 2, 3, 1)]
        client.main(self.args + ["--run", "--limit", "2"])
        first = sub.read_scores(self.csv)[0]
        self.assertEqual(first["judge_2_structure"], "100")
        self.assertEqual(first["judge_3_structure"], "")
        client.main(self.args + ["--run", "--limit", "2"])
        self.assertEqual(self.transport.call_count, 4)
        self.assertEqual(conn.request.call_count, 4)
        for n, call in enumerate(conn.request.call_args_list):
            self.assertEqual(call.args, ("POST", "/api/v1/chat/completions"))
            self.assertEqual(self.transport.call_args_list[n].args, ("openrouter.ai",))
            body = json.loads(call.kwargs["body"])
            self.assertEqual(body["model"], self.models[n % 3]["id"])
            self.assertEqual(body["reasoning"]["effort"], self.models[n % 3]["reasoning"])
            self.assertFalse(body["provider"]["allow_fallbacks"])
            system, user = body["messages"]
            self.assertEqual(system, {"role": "system", "content": sub.RUBRIC.read_text(encoding="utf-8")})
            self.assertEqual(json.loads(user["content"]), {k: self.pairs[n // 3][k]
                                                         for k in ("input_text", "output_text")})
        rows = sub.read_scores(self.csv)
        self.assertEqual(rows[0]["judge_3_readability"], "100")
        self.assertEqual(rows[1]["judge_1_meaning"], "100")
        self.assertEqual(rows[1]["judge_2_grammar_syntax"], "")
        self.assertEqual(rows[0]["pangram_returned_model"], "4.1")
        self.assertNotIn("mock-secret", self.log.getvalue())
        self.assertNotIn("Private", self.log.getvalue())

    def test_invalid_response_no_retry_and_no_overwrite(self):
        conn = self.transport.return_value
        for answer in (self.answer(1, status=302), self.answer(1, status=429), self.answer(1, model="other"),
                       self.answer(1, grades={"meaning": 100}), self.answer(1, grades={**self.grades, "meaning": True}),
                       self.answer(1, grades={**self.grades, "grammar_syntax": 80}), TimeoutError("mock-secret")):
            before = self.csv.read_bytes()
            conn.reset_mock()
            conn.getresponse.side_effect = [answer]
            with self.assertRaises(ValueError) as err:
                client.main(self.args + ["--run", "--limit", "3"])
            self.assertNotIn("mock-secret", str(err.exception))
            self.assertEqual(conn.request.call_count, 1)
            self.assertEqual(before, self.csv.read_bytes())

    def test_partial_success_preserved_and_invalid_existing_grade_refused(self):
        conn = self.transport.return_value
        conn.getresponse.side_effect = [self.answer(1), self.answer(2, status=500)]
        with self.assertRaises(ValueError):
            client.main(self.args + ["--run", "--limit", "3"])
        self.assertEqual(sub.read_scores(self.csv)[0]["judge_1_readability"], "100")
        self.rows[-1]["judge_3_readability"] = "80"
        write_csv(self.csv, self.rows)
        with self.assertRaises(ValueError):
            client.main(self.args + ["--run", "--limit", "1"])
        self.assertEqual(conn.request.call_count, 2)

    def test_does_not_overwrite_a_concurrent_edit(self):
        def edit_during_request():
            self.rows[1]["pangram_human_score"] = "73"
            write_csv(self.csv, self.rows)
            return self.answer(1)

        self.transport.return_value.getresponse.side_effect = edit_during_request
        with self.assertRaisesRegex(ValueError, "changed"):
            client.main(self.args + ["--run", "--limit", "3"])
        self.assertEqual(self.transport.call_count, 1)
        self.assertEqual(sub.read_scores(self.csv), self.rows)
        self.assertEqual(list(self.private.iterdir()), [self.csv])

    def test_draw_limits_and_tampering(self):
        audit = self.private / "entry" / "audit"
        audit.mkdir(parents=True)
        subset = self.pairs[::10]
        draw = sub.commitments(subset, {p["sample_id"]: sub.catalog()[p["sample_id"]] for p in subset})
        (audit / "draw.json").write_bytes(sub.compact({"pairs": draw}))
        write_csv(audit / "pairs.csv", subset)
        write_csv(audit / "scores.csv", self.rows[::10])
        args = ["--audit-dir", str(audit), "--run", "--limit"]
        with self.assertRaises(SystemExit):
            client.main(args + ["16"])
        self.transport.return_value.getresponse.side_effect = [self.answer(1)]
        client.main(args + ["1"])
        self.assertEqual(sub.read_scores(audit / "scores.csv")[0]["judge_1_structure"], "100")
        self.assertFalse(sub.read_scores(self.csv)[0]["judge_1_structure"])
        subset[-1]["output_text"] += "edit"
        write_csv(audit / "pairs.csv", subset)
        with self.assertRaises(ValueError):
            client.main(args + ["1"])
        self.assertEqual(self.transport.call_count, 1)
