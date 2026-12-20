#!/usr/bin/env python3
"""Freeze public methodology projections from exact report commits; never overwrite."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


REPOSITORY_URL = "https://github.com/StealthGPT-Labs/humanizer-benchmark"
PROJECTION_VERSION = "public-methodology-metadata-v1"
# The first December archive was published on the website, with a month-only
# URL and a source commit in the website repository. Import that edition
# byte-for-byte rather than inventing a second archive or changing its pin.
WEBSITE_EDITION = "2026-12"
WEBSITE_MIRROR_COMMIT = "b006ad976fcf41183232d51ca06f8b2b5ce30b87"
REPORT_RE = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\Z")
SHA_RE = re.compile(r"[0-9a-f]{40}\Z")
SECRET_RE = re.compile(rb"(?:\bsk-(?:or-|proj-)?[A-Za-z0-9_-]{20,}|\b(?:ak|ink)_live_[A-Za-z0-9_-]{16,}|\bBearer\s+[A-Za-z0-9._~+/-]{24,})", re.I)
ADMIN_KEYS = {"operator", "operated_by", "owner", "ownership", "attribution", "contributors"}
PRIVATE_KEYS = {
    "api_key", "apikey", "authorization", "access_token", "secret", "system_prompt",
    "systemprompt", "judge_prompt", "judge_prompts", "schemas_and_prompts", "raw_response",
    "raw_responses", "raw_outputs", "output_text", "input_text", "private_code",
    "private_implementation", "internal_schema", "internal_schemas", "private_routing",
}
ADMIN_LINES = (
    re.compile(r"^\s*\|\s*Operator\s*\|", re.I),
    re.compile(r"^\s*-\s*(?:The benchmark was built by|Built by) .*(?:whose product participates|its product participates)", re.I),
)


class ArchiveError(ValueError):
    pass


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArchiveError(f"Cannot read JSON: {path}") from exc


def checked_report(value):
    if value != WEBSITE_EDITION and not REPORT_RE.fullmatch(value):
        raise ArchiveError("Report ID must be a dated report slug, without path components")
    return value


def checked_commit(value):
    if not SHA_RE.fullmatch(value):
        raise ArchiveError("Source commit must be a complete 40-character lowercase Git SHA")
    return value


def blob(repository, commit, path, optional=False):
    result = subprocess.run(
        ["git", "-C", str(repository), "show", f"{checked_commit(commit)}:{path}"],
        capture_output=True,
    )
    if result.returncode:
        if optional:
            exists = subprocess.run(
                ["git", "-C", str(repository), "cat-file", "-e", f"{commit}^{{commit}}"],
                capture_output=True,
            )
            if exists.returncode == 0:
                return None
        raise ArchiveError(f"Source file unavailable at pinned commit: {path}")
    return result.stdout


def reject_private(value, path="document"):
    if isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in PRIVATE_KEYS:
                raise ArchiveError(f"Private payload field cannot enter a public archive: {path}.{key}")
            reject_private(item, f"{path}.{key}")
    elif isinstance(value, list):
        for item in value:
            reject_private(item, path)


def reject_credentials(data, source_path):
    if SECRET_RE.search(data):
        raise ArchiveError(f"Credential-shaped content cannot enter a public archive: {source_path}")


def without_attribution(value):
    if isinstance(value, dict):
        return {k: without_attribution(v) for k, v in value.items() if k.lower() not in ADMIN_KEYS}
    if isinstance(value, list):
        return [without_attribution(v) for v in value]
    return value


def project_readme(data):
    """Remove administrative identity lines only; retain every methodological line."""
    lines = data.decode("utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not any(p.search(line) for p in ADMIN_LINES)]
    return "".join(kept).encode("utf-8"), len(lines) - len(kept)


def metadata_rows(value, field, keep):
    rows = []
    if isinstance(value, dict):
        if field in value:
            row = {k: value[k] for k in keep if k in value}
            if row not in rows:
                rows.append(row)
        for child in value.values():
            for row in metadata_rows(child, field, keep):
                if row not in rows:
                    rows.append(row)
    elif isinstance(value, list):
        for child in value:
            for row in metadata_rows(child, field, keep):
                if row not in rows:
                    rows.append(row)
    return rows


def project_summary(summary):
    reject_private(summary)
    clean = without_attribution(summary)
    result = {k: v for k, v in clean.items() if k not in {"results", "source_files", "quality_benchmarks"}}
    quality = clean.get("quality_benchmarks")
    if isinstance(quality, dict):
        result["quality_benchmarks"] = {k: v for k, v in quality.items() if k != "results"}
        result["quality_benchmarks"]["definitions"] = metadata_rows(
            quality.get("results", []), "benchmark", ("benchmark", "definition"),
        )
    if not clean.get("detectors"):
        result["detector_models"] = metadata_rows(
            clean.get("results", []), "detector",
            ("detector", "model_used", "resolved_version", "model_version_resolved", "model_version", "version", "observed_versions"),
        )
    return result


def source_info(commit, path, data):
    return {
        "repository": REPOSITORY_URL, "commit": commit, "path": path,
        "url": f"{REPOSITORY_URL}/blob/{commit}/{path}",
        "sha256": digest(data), "bytes": len(data),
    }


def website_edition(repository, commit):
    """Read the one pre-existing cross-repository archive from its immutable import."""
    def imported(path):
        return blob(repository, WEBSITE_MIRROR_COMMIT, path)

    index = json.loads(imported("methodology-archive/index.json"))
    entry = next(e for e in index["entries"] if e["id"] == WEBSITE_EDITION)
    if commit != entry["source"]["commit"]:
        raise ArchiveError("Original December website source commit changed")
    contents = {item["name"]: imported(item["path"]) for item in entry["files"]}
    manifest = json.loads(contents["manifest.json"])
    for evidence in manifest["downloadableEvidence"]:
        source = evidence["source"]
        path = f"reports/{WEBSITE_EDITION}/data/{Path(source['path']).name}"
        data = imported(path)
        if source["commit"] != commit or len(data) != source["bytes"] or digest(data) != source["sha256"]:
            raise ArchiveError(f"Original December website evidence mismatch: {path}")
    return entry, contents


def build_report(repository, descriptor, archived_at):
    report_id = checked_report(descriptor["id"])
    commit = checked_commit(descriptor["commit"])
    if report_id == WEBSITE_EDITION:
        return website_edition(repository, commit)
    prefix = f"reports/{report_id}"
    original_readme = blob(repository, commit, f"{prefix}/README.md")
    original_summary = blob(repository, commit, f"{prefix}/data/summary.json")
    original_method = blob(repository, commit, f"{prefix}/data/methodology.json", optional=True)
    for path, data in [(f"{prefix}/README.md", original_readme), (f"{prefix}/data/summary.json", original_summary), (f"{prefix}/data/methodology.json", original_method)]:
        if data is not None:
            reject_credentials(data, path)
    try:
        summary = project_summary(json.loads(original_summary))
        method = json.loads(original_method) if original_method is not None else None
    except ValueError as exc:
        raise ArchiveError(f"Invalid public source metadata for {report_id}: {exc}") from exc
    if method is not None:
        reject_private(method)
        method = without_attribution(method)
    readme, removed_lines = project_readme(original_readme)
    source = source_info(commit, f"{prefix}/README.md", original_readme)
    label = descriptor.get("label") or original_readme.decode().splitlines()[0].lstrip("# ")
    run_date = descriptor.get("runDate") or summary.get("benchmark_date") or report_id[:10]
    cycle = descriptor.get("cycle") or run_date[:7]
    version = descriptor.get("methodologyVersion") or (method or {}).get("version") or "Not recorded in original report"
    description = descriptor.get("description") or f"Methodology preserved from the {run_date} published report."
    detector_rows = summary.get("detectors") or summary.get("detector_models", [])
    detector_names = list(dict.fromkeys(row.get("name") or row.get("detector") for row in detector_rows if row.get("name") or row.get("detector")))
    continuation = (method or {}).get("continuation", {})
    previous = descriptor.get("previousEditionId") or continuation.get("baseline_report")
    changes = {}
    if previous:
        changes["previousEditionId"] = checked_report(previous)
        changes["changeSummary"] = descriptor.get("changeSummary") or (
            f"Added {continuation.get('added_outputs', 'new')} {continuation.get('added_humanizer', 'humanizer')} outputs; "
            f"preserved {continuation.get('prior_outputs_unchanged', 'the earlier')} previous output scores."
        )
    files = []
    contents = {}

    def add_file(name, data, original_path=None, original_data=None, projection=None):
        item = {
            "name": name, "path": f"methodology-archive/{report_id}/{name}",
            "url": f"/methodology-archive/{report_id}/{name}",
            "sha256": digest(data), "bytes": len(data),
        }
        if original_path is not None:
            item["source"] = source_info(commit, original_path, original_data)
        if projection:
            item["projection"] = projection
        files.append(item)
        contents[name] = data

    add_file("readme.md", readme, f"{prefix}/README.md", original_readme,
             {"version": PROJECTION_VERSION, "removedAdministrativeLines": removed_lines, "methodologicalTextChanged": False})
    add_file("summary.json", encoded(summary), f"{prefix}/data/summary.json", original_summary,
             {"version": PROJECTION_VERSION, "scope": "Methodological metadata and detector versions; aggregate result rows and administrative attribution omitted."})
    if method is not None:
        add_file("methodology.json", encoded(method), f"{prefix}/data/methodology.json", original_method,
                 {"version": PROJECTION_VERSION, "scope": "Original public scoring policy; administrative attribution omitted if present."})
    snapshot = {
        "schemaVersion": 1, "id": report_id, "label": label, "cycle": cycle,
        "runDate": run_date, "status": "completed", "archivedAt": archived_at,
        "methodologyVersion": version, "description": description,
        **changes,
        "source": source, "summary": summary, "methodology": method,
        "projectionVersion": PROJECTION_VERSION,
        "preservation": {
            "sourceFiles": [f["source"] for f in files],
            "methodologicalReadmeTextChanged": False,
            "administrativeReadmeLinesOmitted": removed_lines,
            "unknownHistoricalFields": "Fields absent from the source remain unreported; current defaults are never inserted.",
        },
    }
    add_file("snapshot.json", encoded(snapshot), projection={"version": PROJECTION_VERSION, "scope": "Combined public methodology metadata from the listed pinned source files."})
    entry = {
        "id": report_id, "label": label, "cycle": cycle, "runDate": run_date,
        "archivedAt": archived_at, "status": "completed", "methodologyVersion": version,
        "description": description, "detectorNames": detector_names,
        **changes,
        "source": source, "files": files,
        "snapshotUrl": f"/methodology-archive/{report_id}/snapshot.json",
        "manifestUrl": f"/methodology-archive/{report_id}/manifest.json",
    }
    manifest = {
        "schemaVersion": 1, "archivedAt": archived_at,
        "projectionVersion": PROJECTION_VERSION, "entry": entry,
    }
    manifest_bytes = encoded(manifest)
    # The mutable catalog commits the manifest hash; the manifest cannot hash itself.
    contents["manifest.json"] = manifest_bytes
    indexed_entry = {**entry, "files": [*files, {
        "name": "manifest.json", "path": f"methodology-archive/{report_id}/manifest.json",
        "url": f"/methodology-archive/{report_id}/manifest.json",
        "sha256": digest(manifest_bytes), "bytes": len(manifest_bytes),
        "projection": {"version": PROJECTION_VERSION, "scope": "Entry manifest; its hash is stored externally in the archive index."},
    }]}
    return indexed_entry, contents


def existing_index(root):
    if not root.exists():
        return None
    if not (root / "index.json").exists():
        if any(root.iterdir()):
            raise ArchiveError(f"Nonempty archive lacks index.json: {root}")
        return None
    return read_json(root / "index.json")


def validate_links(entries):
    by_id = {e["id"]: e for e in entries}
    for entry in entries:
        previous = entry.get("previousEditionId")
        if previous and (previous not in by_id or previous == entry["id"] or by_id[previous]["cycle"] != entry["cycle"]):
            raise ArchiveError(f"Invalid previous methodology edition: {entry['id']}")


def verify_archive(root, repository=None):
    index = existing_index(root)
    if not index or index.get("schemaVersion") != 1 or not index.get("entries"):
        raise ArchiveError(f"Archive index is absent or empty: {root}")
    ids = [checked_report(entry["id"]) for entry in index["entries"]]
    if len(ids) != len(set(ids)):
        raise ArchiveError("Archive index contains duplicate report IDs")
    validate_links(index["entries"])
    if {p.name for p in root.iterdir()} != set(ids) | {"index.json"}:
        raise ArchiveError("Archive contains unlisted files or report directories")
    for entry in index["entries"]:
        folder = root / entry["id"]
        if folder.is_symlink():
            raise ArchiveError("Archive report directories must not be symbolic links")
        manifest = read_json(folder / "manifest.json")
        core_entry = {**entry, "files": [f for f in entry["files"] if f["name"] != "manifest.json"]}
        if entry["id"] == WEBSITE_EDITION:
            # The original website manifest put these URLs only in the catalog.
            for key, filename in [("snapshotUrl", "snapshot.json"), ("manifestUrl", "manifest.json")]:
                if core_entry.pop(key, None) != f"/methodology-archive/{WEBSITE_EDITION}/{filename}":
                    raise ArchiveError(f"Invalid December website URL: {key}")
            if digest((folder / "manifest.json").read_bytes()) != "57855a925bbedee53efde08a80e568b8a20c91a766aef2007ceb247be944db67":
                raise ArchiveError("Original December website manifest changed")
        if manifest.get("projectionVersion") != PROJECTION_VERSION or manifest.get("entry") != core_entry:
            raise ArchiveError(f"Index/manifest mismatch: {entry['id']}")
        expected_names = {f["name"] for f in entry["files"]} | {"manifest.json"}
        if {p.name for p in folder.iterdir()} != expected_names:
            raise ArchiveError(f"Unlisted or missing files: {entry['id']}")
        for item in entry["files"]:
            name = item["name"]
            if Path(name).name != name or name not in {"readme.md", "summary.json", "methodology.json", "snapshot.json", "manifest.json"}:
                raise ArchiveError("Unsafe archive file name")
            path = folder / name
            if path.is_symlink():
                raise ArchiveError("Archive files must not be symbolic links")
            data = path.read_bytes()
            if len(data) != item["bytes"] or digest(data) != item["sha256"]:
                raise ArchiveError(f"File hash mismatch: {entry['id']}/{name}")
        if repository is not None:
            expected, contents = build_report(repository, {
                "id": entry["id"], "commit": entry["source"]["commit"],
                "label": entry["label"], "cycle": entry["cycle"],
                "runDate": entry["runDate"], "methodologyVersion": entry["methodologyVersion"],
                "description": entry["description"],
                **{k: entry[k] for k in ["previousEditionId", "changeSummary"] if k in entry},
            }, manifest["archivedAt"])
            if expected != entry or any((folder / name).read_bytes() != data for name, data in contents.items()):
                raise ArchiveError(f"Archive differs from its pinned public sources: {entry['id']}")
    return index


def require_report_coverage(index, repository):
    if repository is None:
        raise ArchiveError("--require-report-coverage requires --repository")
    reports = repository / "reports"
    published = {p.parent.parent.name for p in reports.glob("*/data/summary.json")
                 if (p.parent.parent / "README.md").is_file()}
    archived = {e["id"] for e in index["entries"]}
    missing = sorted(published - archived)
    if missing:
        raise ArchiveError("Published reports missing methodology archives: " + ", ".join(missing))


def export_reports(repository, root, descriptors, archived_at, mirror=None):
    date.fromisoformat(archived_at)
    old = existing_index(root)
    if old:
        verify_archive(root, repository)
    mirror_old = existing_index(mirror) if mirror is not None else None
    if mirror_old:
        verify_archive(mirror, repository)
        if old is None or mirror_old != old:
            raise ArchiveError("Existing website mirror does not match the source archive")
    old_entries = {e["id"]: e for e in (old or {}).get("entries", [])}
    entries = dict(old_entries)
    pending = {}
    for descriptor in descriptors:
        report_id = checked_report(descriptor["id"])
        first_date = read_json(root / report_id / "manifest.json")["archivedAt"] if report_id in old_entries else archived_at
        entry, contents = build_report(repository, descriptor, first_date)
        if report_id in entries and entries[report_id] != entry:
            raise ArchiveError(f"Refusing to overwrite immutable methodology archive: {report_id}. Create a new revision instead.")
        if report_id in pending:
            raise ArchiveError(f"Duplicate export request: {report_id}")
        entries[report_id] = entry
        pending[report_id] = contents
    validate_links(list(entries.values()))
    added_new = any(report_id not in old_entries for report_id in pending)
    index = {"schemaVersion": 1, "archivedAt": (old or {}).get("archivedAt", archived_at),
             "updatedAt": archived_at if added_new else (old or {}).get("updatedAt", archived_at),
             "entries": sorted(entries.values(), key=lambda e: (e["runDate"], e["id"]), reverse=True)}
    # Complete validation happens before the first write. Old report bytes are never rewritten.
    for target in [root] + ([mirror] if mirror is not None else []):
        target.mkdir(parents=True, exist_ok=True)
        for report_id, entry in entries.items():
            folder = target / report_id
            if folder.exists():
                continue
            contents = pending.get(report_id)
            if contents is None:
                contents = {p.name: p.read_bytes() for p in (root / report_id).iterdir()}
            folder.mkdir()
            for name, data in contents.items():
                (folder / name).write_bytes(data)
        new_index = encoded(index)
        if not (target / "index.json").exists() or (target / "index.json").read_bytes() != new_index:
            (target / "index.json").write_bytes(new_index)
        verify_archive(target, repository)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Append pinned public methodology snapshots")
    export.add_argument("--repository", type=Path, default=Path(__file__).resolve().parents[1])
    export.add_argument("--archive-root", type=Path, default=Path(__file__).resolve().parents[1] / "methodology-archive")
    export.add_argument("--archived-at", default=date.today().isoformat())
    export.add_argument("--mirror", type=Path)
    group = export.add_mutually_exclusive_group(required=True)
    group.add_argument("--report")
    group.add_argument("--all", action="store_true")
    export.add_argument("--commit")
    export.add_argument("--label")
    export.add_argument("--cycle")
    export.add_argument("--description")
    export.add_argument("--catalog", type=Path, default=Path(__file__).with_name("methodology_archive_sources.json"))
    verify = commands.add_parser("verify", help="Check file integrity and optionally pinned source projections")
    verify.add_argument("--archive-root", type=Path, default=Path(__file__).resolve().parents[1] / "methodology-archive")
    verify.add_argument("--repository", type=Path)
    verify.add_argument("--require-report-coverage", action="store_true", help="Fail if any public report with README and summary lacks an archive")
    args = parser.parse_args()
    try:
        if args.command == "verify":
            index = verify_archive(args.archive_root, args.repository)
            if args.require_report_coverage:
                require_report_coverage(index, args.repository)
        else:
            if args.all:
                descriptors = read_json(args.catalog)["reports"]
            else:
                if not args.commit:
                    raise ArchiveError("--report requires --commit with the exact published source revision")
                descriptor = {"id": args.report, "commit": args.commit}
                descriptor.update({k: getattr(args, k) for k in ["label", "cycle", "description"] if getattr(args, k)})
                descriptors = [descriptor]
            index = export_reports(args.repository, args.archive_root, descriptors, args.archived_at, args.mirror)
        print(json.dumps({"status": "verified", "reports": len(index["entries"]), "archiveRoot": str(args.archive_root)}))
    except (ArchiveError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"Archive error: {exc}\n")


if __name__ == "__main__":
    main()
