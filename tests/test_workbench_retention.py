"""Offline fixtures for exact prior CityOS public-module retention."""
import copy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from code_bundles import bundle_id, digest
from retain_code import BASE, retain, one_transient_retention_retry
from workbench_retention import (CURRENT_PATHS, ORIGINAL_PATHS, INLINE_PATHS, PARTITIONED_PREDECESSOR_PATHS, MANIFEST, MAX_FILE,
                                 GENERATED, MAX_GENERATED_CONTEXT, file_limit,
                                 assemble_workbenches, prior_entries, validate_entry)

def release(paths, marker):
    bodies = {p: (p + marker).encode() for p in paths}
    files = {p: digest(body) for p, body in bodies.items()}
    entry = {"id": bundle_id(files), "files": files}
    assets = {f"workbench/{entry['id']}/{p}": body for p, body in bodies.items()}
    return entry, assets

def manifest(entries, assets, legacy=False):
    m = {"codeReleases": [], "workbench": {**entries[0], "runtime": "static"},
         "files": {p: digest(b) for p, b in assets.items()}}
    if not legacy:
        m["workbenchReleases"] = entries
    return m

class WorkbenchRetention(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.old, self.assets = release(ORIGINAL_PATHS, "old")
        self.current, self.new_assets = release(CURRENT_PATHS, "new")

    def test_first_successor_retains_original_exact_bytes(self):
        m = manifest([self.old], self.assets, legacy=True)
        calls = []
        def fetch(url, limit):
            calls.append(url)
            if "/release.json?" in url:
                return json.dumps(m).encode()
            return self.assets[url.removeprefix(BASE)]
        self.assertEqual(retain(self.root, one_transient_retention_retry(fetch)), 0)
        self.assertEqual(len(calls), 1 + len(self.assets))
        combined = dict(self.new_assets)
        entries = assemble_workbenches(self.root, self.current, combined)
        self.assertEqual(entries, [self.current, self.old])
        self.assertEqual(combined, {**self.new_assets, **self.assets})
        self.assertTrue(all(p.startswith("workbench/") for p in combined))

    def test_manifest_and_allowlist_reject_unknown_or_unbound_paths(self):
        m = manifest([self.old], self.assets)
        m["files"][next(iter(self.assets))] = "a"*64
        with self.assertRaisesRegex(ValueError, "previous verified release"):
            prior_entries(m)
        bad = copy.deepcopy(self.old)
        bad["files"]["government/research/private.json"] = "a"*64
        bad["id"] = bundle_id(bad["files"])
        with self.assertRaisesRegex(ValueError, "allowlist"):
            validate_entry(bad)
        m = manifest([self.old], self.assets)
        m["workbenchReleases"] = [self.current]
        with self.assertRaisesRegex(ValueError, "disagree"):
            prior_entries(m)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            prior_entries(manifest([self.old, self.old], self.assets))

    def test_corrupt_fetch_fails_before_manifest_and_corrupt_disk_fails_build(self):
        m = manifest([self.old], self.assets)
        def fetch(url, limit):
            return json.dumps(m).encode() if "/release.json?" in url else b"altered"
        with self.assertRaisesRegex(ValueError, "checksum"):
            retain(self.root, fetch)
        self.assertFalse((self.root/"retained-code"/MANIFEST).exists())
        retain(self.root, lambda url,limit: json.dumps(m).encode() if "/release.json?" in url
               else self.assets[url.removeprefix(BASE)])
        (self.root/"retained-code"/next(iter(self.assets))).write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "checksum"):
            assemble_workbenches(self.root, self.current, dict(self.new_assets))

    def test_inline_predecessor_retains_exact_bytes(self):
        old, assets = release(INLINE_PATHS, "inline")
        m = manifest([old], assets)
        retain(self.root,lambda url,limit: json.dumps(m).encode() if "/release.json?" in url else assets[url.removeprefix(BASE)])
        combined=dict(self.new_assets)
        self.assertEqual(assemble_workbenches(self.root,self.current,combined),[self.current,old])
        self.assertEqual(combined,{**self.new_assets,**assets})

    def test_current_plus_six_prior_and_duplicate_current(self):
        pairs = [release(CURRENT_PATHS, str(i)) for i in range(7)]
        entries = [x[0] for x in pairs]
        assets = {p:b for _,a in pairs for p,b in a.items()}
        m = manifest(entries, assets)
        retain(self.root, lambda url,limit: json.dumps(m).encode() if "/release.json?" in url
               else assets[url.removeprefix(BASE)])
        combined = dict(self.new_assets)
        result = assemble_workbenches(self.root,self.current,combined)
        self.assertEqual(result, [self.current]+entries[:6])
        self.assertFalse(any(entries[-1]["id"] in p for p in combined))
        result = assemble_workbenches(self.root,entries[0],dict(pairs[0][1]))
        self.assertEqual(result, entries)

    def test_workbench_path_retry_gate_and_total_bound(self):
        calls = []
        wrapped = one_transient_retention_retry(lambda url,limit: calls.append(url) or b"x")
        wrapped(BASE + next(iter(self.assets)), 512000)
        for p in ("workbench/"+"a"*64+"/government/research/private.json",
                  "workbench/"+"a"*64+"/cityos/main.js?other=1"):
            with self.assertRaisesRegex(ValueError, "Unexpected own-site"):
                wrapped(BASE+p, 512000)
        self.assertEqual(len(calls), 1)
        m = manifest([self.old],self.assets)
        with patch("workbench_retention.MAX_TOTAL", 1), self.assertRaisesRegex(ValueError,"size"):
            retain(self.root,lambda url,limit: json.dumps(m).encode() if "/release.json?" in url
                   else self.assets[url.removeprefix(BASE)])

    def test_retains_generated_context_at_observed_release_size_and_reassembles(self):
        bodies = {p: p.encode() for p in CURRENT_PATHS}
        # PR141 production artifact 15686746752: exact observed size 516755.
        bodies[GENERATED] = b"x" * 516755
        files = {p: digest(b) for p,b in bodies.items()}
        entry = {"id": bundle_id(files), "files": files}
        assets = {f"workbench/{entry['id']}/{p}": b for p,b in bodies.items()}
        m = manifest([entry], assets)
        seen = {}
        def fetch(url, limit):
            if "/release.json?" in url:
                return json.dumps(m).encode()
            path = url.removeprefix(BASE)
            seen[path] = limit
            body = assets[path]
            if len(body) > limit:
                raise ValueError("Retained public response exceeds limit")
            return body
        retain(self.root, one_transient_retention_retry(fetch))
        self.assertGreater(len(bodies[GENERATED]), MAX_FILE)
        self.assertEqual(seen[f"workbench/{entry['id']}/{GENERATED}"], MAX_GENERATED_CONTEXT)
        self.assertTrue(all(seen[f"workbench/{entry['id']}/{p}"] == MAX_FILE for p in bodies if p != GENERATED))
        combined = dict(self.new_assets)
        self.assertEqual(assemble_workbenches(self.root, self.current, combined), [self.current, entry])
        self.assertEqual(combined, {**self.new_assets, **assets})

    def test_generated_exception_does_not_relax_static_or_aggregate_limits(self):
        self.assertEqual(file_limit("cityos/main.js"), 512000)
        self.assertEqual(file_limit(GENERATED), 1048576)
        for name, size in [(GENERATED, MAX_GENERATED_CONTEXT + 1), ("cityos/main.js", MAX_FILE + 1)]:
            with self.subTest(name=name):
                bodies = {p: p.encode() for p in CURRENT_PATHS}
                bodies[name] = b"x" * size
                files = {p: digest(b) for p,b in bodies.items()}
                entry = {"id": bundle_id(files), "files": files}
                assets = {f"workbench/{entry['id']}/{p}": b for p,b in bodies.items()}
                m = manifest([entry], assets)
                # Even if a custom fetch ignores its limit, retention must fail.
                with self.assertRaisesRegex(ValueError, "checksum or size mismatch"):
                    retain(self.root, lambda url,limit: json.dumps(m).encode() if "/release.json?" in url
                           else assets[url.removeprefix(BASE)])
                self.assertFalse((self.root/"retained-code"/MANIFEST).exists())

    def test_institution_module_preserves_exact_partitioned_predecessor(self):
        self.assertEqual(CURRENT_PATHS - PARTITIONED_PREDECESSOR_PATHS, {"app/institution.js"})
        self.assertEqual(PARTITIONED_PREDECESSOR_PATHS, INLINE_PATHS | {"cityos/public-evidence-checkins.js"})
        old, assets = release(PARTITIONED_PREDECESSOR_PATHS, "pre-college")
        m = manifest([old], assets)
        retain(self.root, lambda url,limit: json.dumps(m).encode() if "/release.json?" in url
               else assets[url.removeprefix(BASE)])
        combined = dict(self.new_assets)
        self.assertEqual(assemble_workbenches(self.root,self.current,combined),[self.current,old])
        self.assertEqual(combined,{**self.new_assets,**assets})
        for shape in (INLINE_PATHS | {"app/institution.js"}, ORIGINAL_PATHS | {"app/institution.js"}):
            unsupported, _ = release(shape, "unsupported")
            with self.assertRaisesRegex(ValueError, "allowlist"):
                validate_entry(unsupported)
