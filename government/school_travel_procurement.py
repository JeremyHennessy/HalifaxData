"""Exact cross-check of existing tender observations against public award notices."""
from hashlib import sha256, sha1
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = 'government/research/20261204/school-travel-procurement-references.json'
BLOB = '6db81e6e63c4105957984012006108e498e62eed'
RAW_SHA = '59ed5f4c04b38877d3cabf6e19b6285e4a7458a241d6be9c6ab97081f2cb418a'
CANONICAL_SHA = 'a914bed93199ed51945f28fc9addc5b4d236116c3984d919842916de912c0162'
INDEX_SHA = '4118d8b43061fafc195c9b65504f7ef8589edd4cfec93ddc62e9a3126bbce062'
REVIEW_SHA = '5c3127455432454e413ed4b8d220dc4bc58a56038b73a6ea01f084d997c29827'
PREDECESSOR = 'd868747809d8d769584bc599c6afe061623a2cf4'
IDS = ('HRM-2026-1029', 'HRM-2026-0105', 'HRM-2026-1005', 'HRM-2025-0426')
NULLS = ('currencyCode', 'taxBasis', 'paidAmountCents', 'currentFundingCents', 'unitCostCents', 'schoolInterventionCostCents')
FLAGS = ('originalPublisherBytesRetained', 'sourceContentPublicationAllowed', 'collectionAuthorized', 'modelAdmissionAllowed', 'realWorldActionAllowed', 'actualDecisionAdopted', 'simulatedDecisionAdopted')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, path, limit):
    p = Path(root)
    for part in path.split('/'):
        require(part not in ('', '.', '..'), 'Unsafe research path')
        p = p / part
        require(not p.is_symlink(), 'Symlink research path')
    require(p.is_file() and 0 < p.stat().st_size <= limit, 'Missing or oversized research evidence')
    raw = p.read_bytes()
    require(0 < len(raw) <= limit, 'Research evidence bound')
    return raw


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()


def validate(root=ROOT):
    raw = read(root, PATH, 16384)
    require(sha256(raw).hexdigest() == RAW_SHA and sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == BLOB, 'Exact procurement reference required')
    d = json.loads(raw)
    require(raw == canonical(d) + b'\n' and sha256(canonical(d)).hexdigest() == CANONICAL_SHA, 'Canonical procurement reference mismatch')
    require(d['schemaVersion'] == 'school-travel-procurement-references-v1' and d['knownOn'] == '2026-12-04' and d['classification'] == 'bounded_reported_award_crosscheck_not_project_estimate_or_payment' and d['predecessorSchoolResearchGitBlob'] == PREDECESSOR and all(d[k] is False for k in FLAGS) and d['actualLedgerPostings'] == [], 'Procurement authority boundary')
    index_raw = read(root, 'data/tenders/tender-index.json', 65536)
    review_raw = read(root, 'data/tenders/publication-review.json', 16384)
    require(sha256(index_raw).hexdigest() == d['archiveIndexSha256'] == INDEX_SHA and sha256(review_raw).hexdigest() == d['archiveReviewSha256'] == REVIEW_SHA, 'Exact accepted archive required')
    index, review = json.loads(index_raw), json.loads(review_raw)
    require(review['status'] == 'accepted' and review['indexSha256'] == INDEX_SHA and index['recordCount'] == d['archiveSnapshotRecordCount'] == 33670 and index['amountSemantics']['aggregationAllowed'] is False and index['amountSemantics']['paymentEvidence'] is False, 'Procurement archive review boundary')
    refs = d['references']
    require(tuple(r['tenderId'] for r in refs) == IDS and len({r['archiveObservationId'] for r in refs}) == 4, 'Procurement reference identity')
    require([r['awardDateAgreement'] for r in refs] == [False, True, True, True], 'Preserve award-date disagreement')
    shards = {}
    for r in refs:
        require(all(r[k] is None for k in NULLS) and r['portalAwardSummaryVendorTableConflicts'] is True and r['sourceCurrencySymbol'] == '$', 'No payment, funding or unit-cost inference')
        require(type(r['portalAmountCents']) is int and r['portalAmountCents'] > 0 and r['archiveAmount'].isdigit() and int(r['archiveAmount']) * 100 == r['portalAmountCents'], 'Numeric amount cross-check mismatch')
        require(r['awardDateAgreement'] is (r['portalAwardedOn'] == r['archiveAwardedOn']), 'Award date semantics mismatch')
        path = r['archivePath']
        require(path in ('data/tenders/tenders-025.json', 'data/tenders/tenders-026.json'), 'Unexpected shard')
        if path not in shards:
            meta = next(x for x in index['shards'] if 'data/tenders/' + x['path'] == path)
            shard_raw = read(root, path, 1048576)
            require(len(shard_raw) == meta['bytes'] and sha256(shard_raw).hexdigest() == meta['sha256'], 'Exact tender shard required')
            shard = json.loads(shard_raw)['records']
            require(len(shard) == meta['records'], 'Shard population mismatch')
            shards[path] = shard
        match = [x for x in shards[path] if x['tenderId'] == r['tenderId']]
        require(len(match) == 1, 'Tender reference ambiguous in pinned shard')
        row = match[0]
        require(row['publisherEntityLabel'] == 'Halifax Regional Municipality' and row['id'] == r['archiveObservationId'] and row['sourceRowId'] == r['archiveSourceRowId'] and row['reportedAmount'] == r['archiveAmount'] and row['dateFields']['awarded_date'] == r['archiveAwardedOn'], 'Exact observation binding mismatch')
    return {'sourceGitBlob': BLOB, 'sourceRecordSha256': RAW_SHA, 'canonicalRecordSha256': CANONICAL_SHA, 'record': d}
