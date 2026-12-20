"""Prepare and verify December submissions offline. No provider credentials required."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITION = "2026-12"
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
            "bundle_sha256", "pairs", *META}
    require(type(doc) is dict and set(doc) == keys,
            "Use only the generated public manifest. Never submit raw texts or scores in a PR.")
    validate_metadata({k: doc[k] for k in META})
    require(doc["schema_version"] == "1" and doc["edition"] == EDITION and
            doc["source_manifest_sha256"] == SOURCE_HASH and doc["methodology_sha256"] == METHOD_HASH,
            "Wrong edition, source list or protocol.")
    require(isinstance(doc["bundle_sha256"], str) and HASH.fullmatch(doc["bundle_sha256"]),
            "Invalid private file digest.")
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


def prepare(meta, pairs, sources):
    validate_metadata(meta)
    require(type(pairs) is list and len(pairs) == len(sources) == 50, "Exactly 50 pairs are required.")
    commitments = []
    for sid, pair in zip(sources, pairs):
        require(type(pair) is dict and set(pair) == set(FIELDS) and pair["sample_id"] == sid,
                f"{sid}: expected this sample in sequence and exactly three columns.")
        for field in FIELDS[1:]:
            value = pair[field]
            require(isinstance(value, str) and value.strip() and "\0" not in value
                    and len(value.encode()) <= 32768, f"{sid}: empty, invalid or oversized {field}.")
        commitments.append(dict(sample_id=sid, source_sha256=digest(pair["input_text"].encode()),
                                output_sha256=digest(pair["output_text"].encode()),
                                output_words=len(pair["output_text"].split())))
    bundle = compact(dict(edition=EDITION, slug=meta["slug"], pairs=pairs))
    require(len(bundle) <= MAX_BUNDLE, "Private file exceeds 1 MiB.")
    doc = dict(schema_version="1", edition=EDITION, **meta, source_manifest_sha256=SOURCE_HASH,
               methodology_sha256=METHOD_HASH, bundle_sha256=digest(bundle), pairs=commitments)
    return validate_public(doc, sources), bundle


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


def pack(meta, csv_path):
    doc, raw = prepare(meta, read_template(csv_path), catalog())
    filename = meta["slug"] + ".json"
    public_path, private_path = PUBLIC / filename, PRIVATE / filename
    require(not public_path.exists() and not private_path.exists(),
            "A file already exists for this slug. Move your previous files aside before repacking.")
    write_new(private_path, raw, PRIVATE)
    write_new(public_path, (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode(), PUBLIC)
    print("Public PR file:", public_path.relative_to(ROOT))
    print("Private upload only:", private_path.relative_to(ROOT))
    print("Private file SHA-256:", doc["bundle_sha256"])


def check_public(raw, filename):
    require(len(raw) <= MAX_PUBLIC, "Public manifest exceeds 24 KiB.")
    doc = validate_public(read_json(raw), catalog())
    require(filename == doc["slug"] + ".json", "Manifest filename must match the tool slug.")
    return doc


def review(doc, raw):
    require(len(raw) <= MAX_BUNDLE and digest(raw) == doc["bundle_sha256"],
            "The private upload does not match this public manifest.")
    bundle = read_json(raw)
    require(type(bundle) is dict and set(bundle) == {"edition", "slug", "pairs"},
            "Invalid private upload format.")
    sources = catalog()
    rebuilt, expected = prepare({k: doc[k] for k in META}, bundle["pairs"], sources)
    require(rebuilt == doc and raw == expected, "The submitted pairs do not reproduce the commitments.")
    return [dict(record_id=f"{doc['slug']}--{p['sample_id']}", humanizer=doc["name"],
                 humanizer_id=doc["slug"], **p, source_words=int(sources[p["sample_id"]]["words"]),
                 source_text=pair["input_text"], output_text=pair["output_text"])
            for p, pair in zip(doc["pairs"], bundle["pairs"])]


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
    print("Public commitments validated. Private text verification and independent scoring still required.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    make = modes.add_parser("pack", help="Make public commitments and a private review file.")
    make.add_argument("csv", type=Path)
    for field in META:
        make.add_argument("--" + field.replace("_", "-"), required=True)
    check = modes.add_parser("check", help="Check public commitments only.")
    verify = modes.add_parser("review", help="Verify private evidence against the PR and optionally check reviewer scores.")
    for command in (check, verify):
        command.add_argument("manifest", type=Path)
    verify.add_argument("bundle", type=Path)
    verify.add_argument("--export", action="store_true", help="Create private/<slug>/dataset.jsonl for the official scorers.")
    verify.add_argument("--scores", type=Path, help="Check an independent reviewer's December scores CSV.")
    verify.add_argument("--report", action="store_true",
                        help="With --scores, write 50 checked rows to private/<slug>/results.csv.")
    pr = modes.add_parser("check-pr", help="Validate a proposed Git change from trusted code.")
    pr.add_argument("base")
    pr.add_argument("head")
    args = parser.parse_args()
    if args.mode == "review" and args.report and not args.scores:
        parser.error("--report requires --scores")
    if args.mode == "check-pr":
        return check_pr(args.base, args.head)
    if args.mode == "pack":
        return pack({k: getattr(args, k) for k in META}, args.csv)
    doc = check_public(bounded(args.manifest, MAX_PUBLIC), args.manifest.name)
    if args.mode == "check":
        print("Valid public manifest. Private evidence and scores still require review.")
        return
    records = review(doc, bounded(args.bundle, MAX_BUNDLE))
    print("Verified 50 exact text pairs against the PR and the frozen December inputs.")
    folder = PRIVATE / doc["slug"]
    if args.scores:
        if __package__:
            from .submission_scores import review_scores
        else:
            from submission_scores import review_scores
        report = io.StringIO(newline="") if args.report else None
        summary = review_scores(doc, args.scores, report=report)
        print(json.dumps(summary, indent=2, allow_nan=False))
        if report is not None:
            path = folder / "results.csv"
            write_new(path, report.getvalue().encode("utf-8"), folder)
            print("Contributor results saved locally:", path.relative_to(ROOT))
    if args.export:
        write_new(folder / "dataset.jsonl", b"".join(compact(r) + b"\n" for r in records), folder)
        print("Exported a private dataset. No detector or judge requests were sent.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, RecursionError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Submission check failed: {exc}") from None
