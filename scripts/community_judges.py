"""Fill missing community judge grades locally. Dry run unless --run and --limit are set."""
import argparse
import csv
import http.client
import os
import tempfile
from pathlib import Path

if __package__:
    from . import submission_scores as scoring, submissions as sub
else:
    import submission_scores as scoring
    import submissions as sub

PROVIDERS = {"openai": ["openai"], "anthropic": ["anthropic"],
             "google": ["google-ai-studio", "google-vertex"]}
RESPONSE_LIMIT = 1024 * 1024


def _request(model, pair, rubric, key, metrics):
    message = {k: pair[k] for k in ("input_text", "output_text")}
    body = sub.compact({
        "model": model["id"], "stream": False,
        "provider": {"only": PROVIDERS[model["id"].split("/")[0]], "allow_fallbacks": False},
        "reasoning": {"effort": model["reasoning"], "exclude": True},
        "messages": [{"role": "system", "content": rubric},
                     {"role": "user", "content": sub.compact(message).decode("utf-8")}],
    })
    # A single HTTPS exchange. No redirects, automatic retries or response logs.
    conn = http.client.HTTPSConnection("openrouter.ai", timeout=300)
    try:
        conn.request("POST", "/api/v1/chat/completions", body=body,
                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"OpenRouter returned HTTP {response.status}.")
        raw = response.read(RESPONSE_LIMIT + 1)
    except (OSError, http.client.HTTPException, UnicodeError):
        raise ValueError("OpenRouter transport failed.") from None
    finally:
        conn.close()
    if len(raw) > RESPONSE_LIMIT:
        raise ValueError("OpenRouter returned an oversized response.")
    try:
        data = sub.read_json(raw)
        if data.get("model") != model["id"]:
            raise ValueError
        choice, = data["choices"]
        msg = choice["message"]
        if (data.get("error") or choice.get("error") or choice.get("finish_reason") != "stop"
                or msg.get("role") != "assistant" or msg.get("refusal") or msg.get("tool_calls")):
            raise ValueError
        grades = sub.read_json(msg["content"].encode("utf-8"))
        if grades.keys() != metrics.keys() or any(type(n) is not int for n in grades.values()):
            raise ValueError
        for field, value in grades.items():
            scoring._grade(field, str(value), "judge")
        return grades
    except (ValueError, AttributeError, KeyError, TypeError, RecursionError):
        raise ValueError("Model ID mismatch, incomplete response or invalid grades.") from None


def _audit_pairs(folder, sources):
    private = sub.PRIVATE.resolve()
    sub.require(folder.resolve() == folder.absolute() and folder.name == "audit"
                and folder.resolve().parent.parent == private, "Use private/<slug>/audit.")
    draw = sub.read_json(sub.bounded(folder / "draw.json", sub.MAX_BUNDLE))
    approved = draw.get("pairs") if isinstance(draw, dict) else None
    sub.require(isinstance(approved, list) and len(approved) == 5
                and all(isinstance(p, dict) and isinstance(p.get("sample_id"), str)
                        and p["sample_id"] in sources for p in approved),
                "Expected five frozen commitments in draw.json.")
    selected = {p["sample_id"]: sources[p["sample_id"]] for p in approved}
    pairs = sub.read_template(folder / "pairs.csv")
    sub.require(len(selected) == 5 and list(selected) == sorted(selected), "Expected five distinct audit IDs in order.")
    sub.require(sub.commitments(pairs, selected) == approved, "Audit pairs differ from the fixed draw.")
    return pairs, approved


def _pending(pairs, expected, rows, models, metrics):
    sub.require(len(rows) == len(pairs) == len(expected), "Wrong number of score rows.")
    fields = set(scoring.evidence_columns())
    pending = []
    for pair, ref, row in zip(pairs, expected, rows, strict=True):
        sid = ref["sample_id"]
        sub.require(row.keys() == fields and all(type(v) is str for v in row.values())
                    and all(row[k] == ref[k] for k in ("sample_id", "source_sha256", "output_sha256")),
                    f"{sid}: score row or text hash mismatch.")
        for i, model in enumerate(models, 1):
            prefix = f"judge_{i}_"
            if all(row[prefix + k] == "" for k in metrics):
                pending.append((pair, row, i, model))
            else:
                for k in metrics:
                    scoring._grade(k, row[prefix + k], f"{sid}, judge {i}")
    return pending


def _save(path, rows, previous):
    """Replace the score sheet only after a complete, validated judge response."""
    new = sub.csv_bytes(scoring.evidence_columns(), rows)
    sub.require(len(new) <= sub.MAX_BUNDLE, "Updated scores would exceed 1 MiB.")
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(new)
            tmp.flush()
            os.fsync(tmp.fileno())
        sub.require(sub.bounded(path, sub.MAX_BUNDLE) == previous, "Score file changed during review. Stopping.")
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return new


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completed", type=Path, nargs="?", help="Completed CSV with 50 frozen pairs.")
    parser.add_argument("--audit-dir", type=Path, help="Use private/<slug>/audit from a five-sample draw.")
    parser.add_argument("--run", action="store_true", help="Send paid requests using OPENROUTER_API_KEY.")
    parser.add_argument("--limit", type=int, help="Hard cap on paid requests for this invocation.")
    args = parser.parse_args(argv)
    if bool(args.completed) == bool(args.audit_dir):
        parser.error("Choose completed.csv or --audit-dir, exclusively.")
    maximum = 15 if args.audit_dir else 150
    if args.run != (args.limit is not None) or (args.run and not 1 <= args.limit <= maximum):
        parser.error(f"For paid requests use --run --limit N, with N between 1 and {maximum}.")
    sources = sub.catalog()
    if args.audit_dir:
        pairs, expected = _audit_pairs(args.audit_dir, sources)
    else:
        pairs = sub.read_template(args.completed)
        expected = sub.commitments(pairs, sources)
    path = (args.audit_dir or sub.PRIVATE) / "scores.csv"
    sub.require(path.absolute() == path.resolve() and path.is_file(), "Expected a regular private scores.csv.")
    previous = sub.bounded(path, sub.MAX_BUNDLE)
    rows = sub.read_scores(path)
    sub.require(sub.bounded(path, sub.MAX_BUNDLE) == previous, "Score file changed during validation.")
    rules = scoring._reference()[0]
    metrics = rules["quality_weights_percent"]
    pending = _pending(pairs, expected, rows, rules["quality_models"], metrics)
    print(f"{len(pending)} of {maximum} judge reports missing.")
    if not args.run:
        print("Dry run. No requests sent or files changed.")
        return
    if not pending:
        return
    key = os.environ.get("OPENROUTER_API_KEY", "")
    sub.require(key and key.isascii() and key.isprintable() and not any(c.isspace() for c in key),
                "Set OPENROUTER_API_KEY locally.")
    rubric = sub.RUBRIC.read_text(encoding="utf-8")
    sub.require(rubric.strip(), "The public judging prompt is empty.")
    for pair, row, i, model in pending[:args.limit]:
        label = f"{pair['sample_id']}, judge {i}"
        try:
            grades = _request(model, pair, rubric, key, metrics)
        except ValueError as error:
            raise ValueError(f"{label}: {error} Stopped without retrying.") from None
        row.update({f"judge_{i}_{k}": str(v) for k, v in grades.items()})
        previous = _save(path, rows, previous)
        print(f"{label} saved.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, csv.Error, UnicodeError, RecursionError):
        raise SystemExit("Could not read or save a private file. Check the CSVs and paths.") from None
    except ValueError as error:
        raise SystemExit(f"Quality check stopped. {error}") from None
