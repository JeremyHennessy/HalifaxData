"""Bounded retention of already-published, exact CityOS workbench modules only."""
import json
import re
from code_bundles import MAX_RELEASES, bundle_id, digest
from cityos_publication import CODE_FILES, GENERATED, EVIDENCE_PARTITION, MAX_GENERATED_CONTEXT, MAX_EVIDENCE_PARTITION, read

# Explicit supported release shapes; do not allow an arbitrary source path.
INLINE_PATHS = frozenset((*CODE_FILES, GENERATED)) - {"app/institution.js"}
ORIGINAL_PATHS = INLINE_PATHS - {"cityos/history-view.js"}
PARTITIONED_PREDECESSOR_PATHS = INLINE_PATHS | {EVIDENCE_PARTITION}
CURRENT_PATHS = PARTITIONED_PREDECESSOR_PATHS | {"app/institution.js"}
SUPPORTED_PATHS = (ORIGINAL_PATHS, INLINE_PATHS, PARTITIONED_PREDECESSOR_PATHS, CURRENT_PATHS)
MAX_FILE = 512_000
MAX_TOTAL = 32_000_000
MANIFEST = "workbench-manifest.json"

def file_limit(name):
    return MAX_GENERATED_CONTEXT if name == GENERATED else MAX_EVIDENCE_PARTITION if name == EVIDENCE_PARTITION else MAX_FILE

def validate_entry(entry):
    if not isinstance(entry, dict) or set(entry) != {"id", "files"}:
        raise ValueError("Invalid workbench retention entry")
    ident, files = entry["id"], entry["files"]
    if (not isinstance(ident, str) or not re.fullmatch(r"[a-f0-9]{64}", ident)
        or not isinstance(files, dict) or frozenset(files) not in SUPPORTED_PATHS
        or any(not isinstance(h, str) or not re.fullmatch(r"[a-f0-9]{64}", h)
               for h in files.values()) or bundle_id(files) != ident):
        raise ValueError("Workbench release identity or allowlist mismatch")
    return entry

def validate_list(entries):
    if not isinstance(entries, list) or len(entries) > MAX_RELEASES:
        raise ValueError("Invalid workbench retention list")
    seen = set()
    for entry in entries:
        validate_entry(entry)
        if entry["id"] in seen:
            raise ValueError("Duplicate retained workbench")
        seen.add(entry["id"])
    return entries

def relative(entry, name):
    return f"workbench/{entry['id']}/{name}"

def allowed_path(path):
    match = re.fullmatch(r"workbench/[a-f0-9]{64}/(.+)", path)
    return match is not None and match[1] in CURRENT_PATHS

def prior_entries(manifest):
    if not isinstance(manifest, dict):
        raise ValueError("Invalid previous release manifest")
    if "workbench" not in manifest:
        if "workbenchReleases" in manifest:
            raise ValueError("Workbench retention without current workbench")
        return []
    current = manifest["workbench"]
    if not isinstance(current, dict) or not {"id", "files"} <= current.keys():
        raise ValueError("Invalid current workbench")
    entry = validate_entry({k: current[k] for k in ("id", "files")})
    entries = validate_list(manifest.get("workbenchReleases", [entry]))
    if not entries or entries[0] != entry:
        raise ValueError("Current workbench and retention list disagree")
    all_files = manifest.get("files")
    if not isinstance(all_files, dict):
        raise ValueError("Missing previous public asset manifest")
    for candidate in entries:
        for name, sha in candidate["files"].items():
            if all_files.get(relative(candidate, name)) != sha:
                raise ValueError("Workbench file not in previous verified release")
    return entries

def retain_workbenches(root, manifest, fetch, base):
    entries = prior_entries(manifest)
    destination = root / "retained-code"
    destination.mkdir(exist_ok=True)
    if destination.is_symlink():
        raise ValueError("Symlink in workbench retention directory")
    total = 0
    for entry in entries:
        for name, sha in entry["files"].items():
            path = relative(entry, name)
            limit = file_limit(name)
            try:
                body = fetch(base + path, limit)
            except ValueError as error:
                raise ValueError(f"Prior workbench fetch failed for {path}: {error}") from error
            total += len(body)
            if not 0 < len(body) <= limit or total > MAX_TOTAL or digest(body) != sha:
                raise ValueError(f"Prior workbench checksum or size mismatch: {path}")
            target = destination
            parts = path.split("/")
            for part in parts[:-1]:
                target = target / part
                target.mkdir(exist_ok=True)
                if target.is_symlink():
                    raise ValueError("Symlink in workbench retention path")
            target = target / parts[-1]
            if target.is_symlink():
                raise ValueError("Symlink in workbench retention file")
            target.write_bytes(body)
    marker = destination / MANIFEST
    if marker.is_symlink():
        raise ValueError("Symlink in retained workbench manifest")
    marker.write_text(json.dumps(entries, indent=2) + "\n")
    return len(entries)

def assemble_workbenches(root, current, assets):
    current_entry = validate_entry({k: current[k] for k in ("id", "files")})
    entries = [current_entry]
    retained = root / "retained-code"
    marker = retained / MANIFEST
    if marker.exists() or marker.is_symlink():
        prior = validate_list(json.loads(read(root, "retained-code/" + MANIFEST, 2_000_000)))
        total = 0
        for entry in prior:
            if entry["id"] == current_entry["id"]:
                continue
            if len(entries) >= MAX_RELEASES:
                break
            entries.append(entry)
            for name, sha in entry["files"].items():
                path = relative(entry, name)
                body = read(root, "retained-code/" + path, file_limit(name))
                total += len(body)
                if total > MAX_TOTAL or digest(body) != sha:
                    raise ValueError("Retained workbench checksum or size mismatch")
                if path in assets:
                    raise ValueError("Retained workbench path collision")
                assets[path] = body
    return entries
