"""Package self-scored December submissions and audit them offline."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITION = "2026-12"
RUBRIC = ROOT / "docs/community-judge.txt"
SAMPLE_SIZE = 5
REPORT = ROOT / "reports/2026-12-19-ecogpt-comparison/data"
PUBLIC = ROOT / "submissions" / EDITION
PRIVATE = ROOT / "private"
SOURCE_HASH = "bf578d14d1911b5ecc20ac6b0b6f6141d7e5112224fd99ce5701b93cbadf0c4a"
METHOD_HASH = "841740ba3b7b1454d026aa29697b50288310b00edb384a4dfc643263158c26e9"
MAX_BUNDLE = 1024 * 1024
MAX_PUBLIC = 24 * 1024
FIELDS = ("sample_id", "input_text", "output_text")
META = ("slug", "name", "website", "model", "settings", "run_date")
SLUG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
HASH = re.compile(r"[0-9a-f]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def bounded(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "File exceeds the size limit.")
    return raw


def read_json(raw):
    def unique(fields):
        result = dict(fields)
        require(len(result) == len(fields), "Duplicate JSON key.")
        return result

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def catalog():
    catalog_path = REPORT / "source-commitments.csv"
    require(digest(catalog_path.read_bytes()) == SOURCE_HASH and
            digest((REPORT / "methodology.json").read_bytes()) == METHOD_HASH,
            "The pinned source list or protocol changed. Use an unmodified checkout.")
    with catalog_path.open(encoding="utf-8", newline="") as stream:
        return {row["sample_id"]: row for row in csv.DictReader(stream)}


def validate_metadata(meta):
    require(set(meta) == set(META) and all(type(v) is str for v in meta.values()),
            "Expected six text fields for the humanizer and run.")
    require(len(meta["slug"]) <= 48 and SLUG.fullmatch(meta["slug"]),
            "Use a lowercase slug starting with a letter, with optional digits and hyphens.")
    require(len(meta["website"]) <= 200 and re.fullmatch(
        r"https://(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}/?",
        meta["website"]), "Use the public HTTPS homepage without parameters or credentials.")
    for k in ("name", "model", "settings"):
        v = meta[k]
        require(v and len(v) <= (140 if k == "settings" else 64) and v == v.strip()
                and v.isprintable() and not re.search(r"[<>{}@\\]|://|(?i:bearer |api[_ -]?key|token=|sk-|[a-z]+_live_)", v),
                f"Provide a short public {k} without contact information, secrets or markup.")
    try:
        run_date = datetime.date.fromisoformat(meta["run_date"])
    except ValueError:
        raise ValueError("Use YYYY-MM-DD for the date of the run.") from None
    require(run_date.isoformat() == meta["run_date"] and
            datetime.date(2026, 12, 10) <= run_date <= datetime.datetime.now(datetime.timezone.utc).date(),
            "Use the actual run date, on or after the December benchmark and no later than today (UTC).")


def validate_public(doc, sources):
    keys = {"schema_version", "edition", "source_manifest_sha256", "methodology_sha256",
            "bundle_sha256", "scores_sha256", "community_rubric_sha256", "pairs", *META}
    require(type(doc) is dict and set(doc) == keys,
            "Use only the generated public manifest. Never submit raw texts or scores in a PR.")
    validate_metadata({k: doc[k] for k in META})
    require(doc["schema_version"] == "2" and doc["community_rubric_sha256"] == digest(RUBRIC.read_bytes()) and doc["edition"] == EDITION and
            doc["source_manifest_sha256"] == SOURCE_HASH and doc["methodology_sha256"] == METHOD_HASH,
            "Wrong edition, source list or protocol.")
    require(isinstance(doc["bundle_sha256"], str) and HASH.fullmatch(doc["bundle_sha256"]),
            "Invalid private file digest.")
    require(isinstance(doc["scores_sha256"], str) and HASH.fullmatch(doc["scores_sha256"]),
            "Invalid score sheet digest.")
    pairs = doc["pairs"]
    require(type(pairs) is list and len(pairs) == len(sources) == 50, "Exactly 50 pairs are required.")
    seen = {row["sha256"] for row in sources.values()}
    for (sid, ref), pair in zip(sources.items(), pairs):
        require(type(pair) is dict and set(pair) == {"sample_id", "source_sha256", "output_sha256", "output_words"},
                f"{sid}: unexpected or missing public fields.")
        require(pair["sample_id"] == sid and pair["source_sha256"] == ref["sha256"],
                f"{sid}: wrong ID, order or frozen input.")
        out = pair["output_sha256"]
        require(isinstance(out, str) and HASH.fullmatch(out) and out not in seen,
                f"{sid}: invalid, duplicated or unchanged output.")
        seen.add(out)
        require(type(pair["output_words"]) is int and 0 < pair["output_words"] <= 32768,
                f"{sid}: invalid word count.")
    return doc


def commitments(pairs, sources):
    require(type(pairs) is list and len(pairs) == len(sources), "Check the number of pairs.")
    seen = {r["sha256"] for r in sources.values()}
    items = []
    for sid, pair in zip(sources, pairs):
        require(type(pair) is dict and set(pair) == set(FIELDS) and pair["sample_id"] == sid,
                f"{sid}: expected this sample in sequence and exactly three columns.")
        for field in FIELDS[1:]:
            value = pair[field]
            require(isinstance(value, str) and value.strip() and "\0" not in value
                    and len(value.encode()) <= 32768, f"{sid}: empty, invalid or oversized {field}.")
        source_hash, output_hash = (digest(pair[k].encode()) for k in FIELDS[1:])
        require(source_hash == sources[sid]["sha256"], f"{sid}: frozen input changed.")
        require(output_hash not in seen, f"{sid}: duplicated or unchanged output.")
        seen.add(output_hash)
        items.append(dict(sample_id=sid, source_sha256=source_hash, output_sha256=output_hash,
                          output_words=len(pair["output_text"].split())))
    return items


def scoring():
    # The isolated PR check uses only the standard library and public commitments.
    if __package__:
        from . import submission_scores
    else:
        import submission_scores
    return submission_scores


def prepare(meta, pairs, sources, scores, report=None):
    validate_metadata(meta)
    refs = commitments(pairs, sources)
    bundle = compact(dict(edition=EDITION, slug=meta["slug"], pairs=pairs, scores=scores))
    require(len(bundle) <= MAX_BUNDLE, "Private file exceeds 1 MiB.")
    doc = dict(schema_version="2", edition=EDITION, **meta, source_manifest_sha256=SOURCE_HASH,
               methodology_sha256=METHOD_HASH, community_rubric_sha256=digest(RUBRIC.read_bytes()),
               scores_sha256=digest(compact(scores)), bundle_sha256=digest(bundle), pairs=refs)
    validate_public(doc, sources)
    summary = scoring().score_evidence(doc, scores, report=report)
    return doc, bundle, summary


def read_scores(path):
    require(path.stat().st_size <= MAX_BUNDLE, "Score CSV too large.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == scoring().evidence_columns(), "Use the generated score sheet header.")
        rows = list(reader)
    require(all(None not in row and None not in row.values() for row in rows), "Malformed score row.")
    return rows


def csv_bytes(fields, rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def score_template(csv_path):
    refs = commitments(read_template(csv_path), catalog())
    write_new(PRIVATE / "scores.csv", csv_bytes(scoring().evidence_columns(), refs), PRIVATE)
    print("Fill private/scores.csv using docs/community-scoring.md. No paid checks were run.")


def read_template(path):
    require(path.stat().st_size <= 2 * MAX_BUNDLE, "CSV too large.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == list(FIELDS), "Use the three original CSV headers, in order.")
        return list(reader)


def write_new(path, raw, folder):
    require(folder.resolve() == folder, "Use a regular directory inside this checkout.")
    folder.mkdir(parents=True, exist_ok=True)
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as file:
        file.write(raw)


def pack(meta, csv_path, scores_path):
    report = io.StringIO(newline="")
    doc, raw, summary = prepare(meta, read_template(csv_path), catalog(), read_scores(scores_path), report)
    filename = meta["slug"] + ".json"
    public_path, private_path = PUBLIC / filename, PRIVATE / filename
    result = PRIVATE / meta["slug"] / "results.csv"
    require(not any(p.exists() for p in (public_path, private_path, result)),
            "Files exist for this slug. Move the previous files aside before repacking.")
    write_new(private_path, raw, PRIVATE)
    write_new(result, report.getvalue().encode("utf-8"), result.parent)
    write_new(public_path, (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode(), PUBLIC)
    print("Self-reported results:", result.relative_to(ROOT))
    print(json.dumps(summary, indent=2, allow_nan=False))
    print("Public PR file:", public_path.relative_to(ROOT))
    print("Private upload only:", private_path.relative_to(ROOT))
    print("Private file SHA-256:", doc["bundle_sha256"])


def check_public(raw, filename):
    require(len(raw) <= MAX_PUBLIC, "Public manifest exceeds 24 KiB.")
    doc = validate_public(read_json(raw), catalog())
    require(filename == doc["slug"] + ".json", "Manifest filename must match the tool slug.")
    return doc


def review(doc, raw, report=None):
    require(len(raw) <= MAX_BUNDLE and digest(raw) == doc["bundle_sha256"],
            "The private upload does not match this public manifest.")
    bundle = read_json(raw)
    require(type(bundle) is dict and set(bundle) == {"edition", "slug", "pairs", "scores"},
            "Invalid private upload format.")
    rebuilt, expected, summary = prepare({k: doc[k] for k in META}, bundle["pairs"], catalog(),
                                         bundle["scores"], report)
    require(rebuilt == doc and raw == expected, "The submitted data do not reproduce the commitments.")
    return bundle, summary


def check_pr(base, head):
    """Read blobs from the proposed tree. Never import or run contributor files."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)

    require(all(re.fullmatch("[0-9a-f]{40}", x) for x in (base, head)), "Expected full commit IDs.")
    files = git("diff", "--no-renames", "--name-only", "-z", base, head, "--").split(b"\0")[:-1]
    if not any(f.startswith((b"submissions/", b"private/")) for f in files):
        print("No submission changes.")
        return
    require(len(files) == 1, "A submission must add only one public manifest.")
    path = files[0].decode("utf-8")
    require(re.fullmatch(r"submissions/2026-12/[a-z0-9-]{1,48}\.json", path),
            "Expected a single manifest under submissions/2026-12/.")
    require(not git("ls-tree", base, "--", path), "Existing submissions are immutable. Use a new slug.")
    require(git("ls-tree", head, "--", path).startswith(b"100644 blob "), "Expected a regular file.")
    spec = f"{head}:{path}"
    require(int(git("cat-file", "-s", spec)) <= MAX_PUBLIC, "Public manifest exceeds 24 KiB.")
    check_public(git("cat-file", "blob", spec), Path(path).name)
    print("Public commitments validated. Private score verification and a random audit are still required.")


def audit(doc, bundle, head, compare):
    """Draw after the reviewed commit is fixed. Never replace an earlier draw."""
    require(re.fullmatch(r"[0-9a-f]{40}", head), "Record the exact 40-character PR head SHA.")
    folder = PRIVATE / doc["slug"] / "audit"
    draw_path = folder / "draw.json"
    lock = dict(head=head, bundle_sha256=doc["bundle_sha256"], scores_sha256=doc["scores_sha256"])
    if not draw_path.exists():
        require(not compare, "Draw the sample before comparing independent checks.")
        selected = sorted(secrets.SystemRandom().sample(range(len(doc["pairs"])), SAMPLE_SIZE))
        draw = dict(**lock, pairs=[doc["pairs"][i] for i in selected])
        write_new(draw_path, compact(draw), folder)
    else:
        draw = read_json(bounded(draw_path, MAX_PUBLIC))
    require(type(draw) is dict and all(draw.get(k) == v for k, v in lock.items()),
            "The existing audit refers to a different revision. Preserve it and use a fresh review directory.")
    rows = draw.get("pairs")
    require(isinstance(rows, list) and len(rows) == SAMPLE_SIZE and
            [r for r in doc["pairs"] if r in rows] == rows, "Invalid audit selection.")
    indexes = [doc["pairs"].index(r) for r in rows]
    texts = [bundle["pairs"][i] for i in indexes]
    expected = csv_bytes(FIELDS, texts)
    pairs_file, sheet = folder / "pairs.csv", folder / "scores.csv"
    if not compare:
        if not pairs_file.exists():
            write_new(pairs_file, expected, folder)
        if not sheet.exists():
            write_new(sheet, csv_bytes(scoring().evidence_columns(), rows), folder)
    require(bounded(pairs_file, MAX_BUNDLE * 2) == expected, "Audit texts changed.")
    if not compare:
        print("Private sample locked for this revision. Check only the 5 pairs in", folder.relative_to(ROOT))
        print("Keep the selection private and record the draw file SHA-256:", digest(draw_path.read_bytes()))
        return
    independent = read_scores(sheet)
    require(len(independent) == len(indexes), "Expected exactly 5 independently checked rows.")
    original = bundle["scores"]
    substituted = original.copy()
    for index, row in zip(indexes, independent):
        substituted[index] = row
    scoring().score_evidence(doc, substituted)
    differences = {}
    for index in indexes:
        a, b = original[index], substituted[index]
        differences[a["sample_id"]] = [k for k in a if a[k] != b[k]]
    print(json.dumps(differences, indent=2))
    require(not any(differences.values()), "Differences require manual investigation. Hold approval.")
    print("Sample observations agree. Maintainer approval is still required.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    sheet = modes.add_parser("score-template", help="Prepare private/scores.csv from the completed rewrites.")
    sheet.add_argument("csv", type=Path)
    make = modes.add_parser("pack", help="Check scores and generate local results, manifest and private upload.")
    make.add_argument("csv", type=Path)
    make.add_argument("--scores", required=True, type=Path, help="Completed 50-row score sheet.")
    for field in META:
        make.add_argument("--" + field.replace("_", "-"), required=True)
    check = modes.add_parser("check", help="Check public commitments only.")
    verify = modes.add_parser("review", help="Check all private pairs and recompute self-reported results offline.")
    for command in (check, verify):
        command.add_argument("manifest", type=Path)
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--report", action="store_true", help="Write the recalculated results.csv.")
    verify.add_argument("--head", help="Commit SHA of the reviewed PR revision for the audit.")
    stage = verify.add_mutually_exclusive_group()
    stage.add_argument("--draw", action="store_true", help="Lock a random five-pair audit for that revision.")
    stage.add_argument("--compare", action="store_true", help="Compare the independent checks with the locked sample.")
    pr = modes.add_parser("check-pr", help="Validate a proposed Git change from trusted code.")
    pr.add_argument("base")
    pr.add_argument("head")
    args = parser.parse_args()
    if args.mode == "check-pr":
        return check_pr(args.base, args.head)
    if args.mode == "score-template":
        return score_template(args.csv)
    if args.mode == "pack":
        return pack({k: getattr(args, k) for k in META}, args.csv, args.scores)
    doc = check_public(bounded(args.manifest, MAX_PUBLIC), args.manifest.name)
    if args.mode == "check":
        print("Valid public manifest. Private score verification and a random audit are still required.")
        return
    if (args.draw or args.compare) != bool(args.head):
        parser.error("Specify --head with --draw or --compare.")
    report = io.StringIO(newline="") if args.report else None
    bundle, summary = review(doc, bounded(args.bundle, MAX_BUNDLE), report)
    print("Matched all 50 pairs and recalculated contributor scores. No provider calls made.")
    if not args.draw:
        print(json.dumps(summary, indent=2, allow_nan=False))
    if args.draw or args.compare:
        audit(doc, bundle, args.head, args.compare)
    if report is not None:
        folder = PRIVATE / doc["slug"]
        write_new(folder / "results.csv", report.getvalue().encode("utf-8"), folder)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, RecursionError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Submission check failed: {exc}") from None
