"""Offline catalogue coverage reconciliation; no source admission or publication."""
import argparse
import json
from pathlib import Path
from government import city_state as state, context_extension as context

MAP_BLOB = "a51a338929182a2222e269aa972b88829c0d1b9a"
RECEIPTS = {
    "transit":"8b21efef3c6c0a9a42ef1f3db8d588413f865d3f",
    "hrm-winter":"9f0a96202530743b311a3a9bb1d721c8f123c088",
    "hrm-facilities":"e8db68f1836b3000e07e33f41fb91663f8ab2536",
    "hrm-capital":"933ba89347e8c0ca0b1db875d7211780b8e2169a",
    "hrm-audits":"7b53d14f8b88960c907444ff336d72f018c8db92",
    "physician-categories":"16eb5686a402a2bdb7231dca10068ec379deec92",
    "nshealth":"bcac1eb29b493b97eafae67a3df9ae05665c9a3d",
    "richmond-register":"fb0b72387b07ee1e4b85c33d170810fb76954179",
    "water-projects":"1f6882df6de2300fd1b6fdca08afe62aeb0075db",
    "shelburne-grants":"3c80b11af12cdb280d9e444236817817e37737cc",
    "ambulance":"07d82c864f281e9496ed9ea9301e95341d2dadfb",
    "housing-audit":"866389e05121d2158d048c7e9d7f8273877c26f2",
    "municipal-capital":"547c22dd6847579d424c8c67f29a32b965b3083b",
    "cash-bridge":"281620a029c2f4228d3c22a3ac20c146c8be3528",
    "authorizations":"bde34d28f16ce3daa8bf7fb058ca934941d8ef48",
    "foundation":"6bea7f2b10e31fab4a5b8c3f1aeda4533ae7eaf5",
    "tenders":"a3b4285d6a7de24b918befd4335ad1071e8b6a76",
    "suppliers":"1b257e497f37ecf9d6d3da4d92c12f8a09404c4b",
    "municipal":"d2c3a2cb1885eeab46248d72549a29ab0b586bba",
    "reporting":"dd9b521edf271856f9cca0e9e977e5cf22402e55",
    "audits":"7635f840bcddecc135fcbc62f07153a8711def05",
    "budget":"31085b13edc2f8dbb48e1968a9e17ce27835b1f8",
    "transfers":"62fff8b39695c60406ddf06495e396e03f02d17b",
    "transfer-links":"0c3cbc3c28560a02485a67808f92b8de683533f5",
    "governance":"dce3726bb3b525b69b1430f60faf9ad8f26b9260",
    "institution":"b175bfd3fd57aae28192564a6ef724fbfa9da99e",
}
# Explicit research dispositions, not an exclusion from the existing public watchdog.
GAPS = {
    "physician-categories":"Provincial categories; geography, overlap and currency require qualification.",
    "nshealth":"Provincial consolidated recognized expenses; no HRM allocation or service-capacity denominator.",
    "richmond-register":"Different municipality; no HRM attribution.",
    "shelburne-grants":"Different municipality; no HRM attribution or payment-to-approval join.",
    "ambulance":"Historical provincial compensation/service scopes differ; HRM capacity attribution not established.",
    "cash-bridge":"Statement arithmetic only; confirm accounting perimeter and no bank/payment inference.",
    "authorizations":"Fiscal clauses are not actual payments or an HRM funding ledger.",
    "foundation":"Text-only retained evidence; original source binaries unavailable.",
    "tenders":"Bounded tender snapshot; HRM-specific identity, stage and completeness not qualified.",
    "suppliers":"Exact labels only; no legal entity or HRM contract relationship inferred.",
    "reporting":"Historical provincial reporting context; not HRM actuals.",
    "budget":"Provincial estimates/forecast, not current approved HRM budget or payments.",
    "transfers":"Provincial transfers; actual HRM counterpart and inter-entity reconciliation needed.",
    "transfer-links":"Candidate links not shared transaction IDs or reconciled accounts.",
    "governance":"Historical order/footnote; not current HRM authority or payment link.",
    "institution":"College/Foundation consolidated scope, not HRM ledger.",
}
MAX_BYTES = 64 * 1024 * 1024

def read(root, relative):
    p=Path(root)
    for part in relative.split("/"):
        state.require(part not in ("", ".", ".."),"Unsafe catalogue path")
        p=p/part
        state.require(not p.is_symlink(),"Symlink requires review")
    state.require(p.is_file() and 0 < p.stat().st_size <= MAX_BYTES,"Missing or oversized catalogue artifact")
    with p.open("rb") as handle:
        raw=handle.read(MAX_BYTES+1)
    state.require(0 < len(raw) <= MAX_BYTES,"Oversized catalogue artifact")
    return raw

def reconcile(root=state.ROOT, cutoff="2026-11-30"):
    raw=read(root,"government/source-map.json")
    state.require(state.git_blob_hash(raw)==MAP_BLOB,"Exact catalogue map required")
    catalogue=json.loads(raw)
    collections=catalogue["collections"]
    ids={c["id"] for c in collections}
    state.require(len(collections)==len(ids)==26 and ids==set(RECEIPTS),"Catalogue identity mismatch")
    base=state.snapshot(root,cutoff)
    ext=context.extension(base,root=root)["proposal"]
    included=set(base["state"]["evidence"])
    supplementary=set(ext["evidence"])
    direct_base=set(state.PINS)
    direct_ext=set(context.PINS)-{"audits"}
    state.require(not direct_base&direct_ext and ids-(direct_base|direct_ext|{"audits"})==set(GAPS),"Coverage classification mismatch")
    rows=[]
    for c in collections:
        k=c["id"]
        evidence=read(root,c["sourcePath"])
        receipt_raw=read(root,c["reviewPath"])
        receipt=json.loads(receipt_raw)
        sha=state.digest(evidence)
        field="indexSha256" if k=="tenders" else "bundleSha256"
        state.require(sha==c["artifactSha256"]==receipt[field] and
                      state.git_blob_hash(receipt_raw)==RECEIPTS[k] and
                      receipt["status"]=="accepted" and receipt["evidenceId"]==c["reviewId"] and
                      receipt["reviewedOn"]==c["reviewedOn"],"Exact catalogue artifact or receipt mismatch: "+k)
        if k in direct_base:
            use="base_historical_context" if k in included else "not_yet_available_at_cutoff"
        elif k in direct_ext:
            use="supplemental_historical_context" if k in supplementary else "not_yet_available_at_cutoff"
        elif k=="audits":
            use="dependency_only" if k in supplementary else "not_yet_available_at_cutoff"
        else:
            use="catalogue_only"
        rows.append({"id":k,"departments":c["departments"],"artifactSha256":sha,
                     "receiptSha256":state.digest(receipt_raw),"receiptGitBlob":RECEIPTS[k],
                     "reviewedOn":c["reviewedOn"],"modelUse":use,"scope":c["scope"],
                     "remainingQualification":GAPS.get(k),"currentStateEligible":False,
                     "actualLedgerEligible":False,"collectionAuthorized":False})
    counts={k:sum(row["modelUse"]==k for row in rows) for k in
            ("base_historical_context","supplemental_historical_context","dependency_only",
             "not_yet_available_at_cutoff","catalogue_only")}
    return {"schemaVersion":"catalogue-coverage-v1","cutoff":cutoff,"snapshotId":base["id"],
            "catalogueEntries":rows,"counts":counts,
            "additionalBaseDependencies":sorted(included-ids),
            "additionalSupplementalDependencies":sorted(supplementary-ids),
            "departmentRouting":{d:{"catalogueEntries":sum(d in row["departments"] for row in rows),
                 "directHistoricalEntries":sum(d in row["departments"] and row["modelUse"] in
                    ("base_historical_context","supplemental_historical_context") for row in rows)}
                    for d in catalogue["departments"]},
            "currentStateVerified":False,"collectionAuthorized":False,"publicationAllowed":False,
            "limits":["Counts are catalogue entries, not sources, assets, transactions or unique observations.",
                      "Grouped stories and optional projections are not exhaustively reverified by this report.",
                      "Department routing is not geographic or legal authority.",
                      "Matching retained bytes and receipts does not qualify current facts or a new collection."]}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",default="2026-11-30")
    args=parser.parse_args()
    print(json.dumps(reconcile(cutoff=args.cutoff),indent=2))
