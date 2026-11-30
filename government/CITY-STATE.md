# City state and hypothetical government ledger — package 02

Status: implementation candidate; repository evidence replay, CI and independent model/security review required. This code is offline, additive, and excluded from the public publisher. No external collection or city operations.

## Admitted historical state

Seven fixed, previously reviewed public projections are pinned to the existing accepted artifact SHA-256 and exact review Git blob identity. Receipt SHA-256 is computed and retained when loading. Each historical observation keeps its source-record ID, evidence/review IDs, source locator, stage, original unit and known-at rule. Date-only evidence reviews are conservatively available from the following UTC calendar day. The snapshot refuses tampered or missing expected eligible artifacts. It does not claim a historically complete information set or recreate what was publicly known at an earlier date.

The operating-fiscal selector is the exact original HRM / Regional Municipality label (11 historical years, 23 fields each). The separate printed Halifax Regional Municipality capital-assets row has nine fields. No identity crosswalk, actual monetary multiplier, complete financial statement or actual ledger is inferred. Transit service and revenue, historical facility assessment groups/categories, sampled capital workplans and winter audit context remain their own scopes. No actual current values, district shapes or service capacity are invented. The 16 district entries are unqualified design slots.

## Private durable scenario record

SQLite on a user-provided private path outside the repository; explicit transactions, synchronous FULL, append-only triggers, content and predecessor hashes, idempotent append and replay of proposals. This is local tamper evidence, not a cryptographic signature or independent external anchor; someone with unrestricted DB/filesystem access can replace history or triggers. Directory permissions are checked on POSIX, not a verified hosted security boundary. Private runtime state remains separate from the disabled source collector. No production storage or job is registered.

The scenario model compares no additional work, half the hypothetical envelope, and the full envelope. All alternatives are independent, use exact integer CAD cents, and journal an assumed capacity and planned allocation to a *budgetary memo ledger*, not assets, cash, approved funds, recognized expenses, invoices, commitments or revenue. The four actual government/utility accounts are unknown and have zero *postings*, not zero balances. No cross-government transfers or actual financial authority are implied. Independent legal, CFO, science and auditor gates remain unfulfilled, so no policy is selected or adopted. The objective register accepts explicit bounded weights or null; no political preference is silently selected. No forecast or present backlog is estimated.

Run only in a local trusted checkout and existing private directory outside it (e.g. mkdir -m 700 /private/path as an illustrative POSIX command; no such location provisioned here):

    python3 government/city_state.py --db /private/path/city.sqlite snapshot --cutoff 2026-11-30
    python3 government/city_state.py --db /private/path/city.sqlite assessment --snapshot-id <returned-id> --mode realistic --budget-cents 25000000 --cost-cents 500000 --capacity 60
    python3 government/city_state.py --db /private/path/city.sqlite audit

CLI snapshots and proposals are rebuilt from fixed inputs; corrupted records stop the audit. Unit test: python3 -m unittest discover -s tests -p test_government_state.py. No public app integration of private SQLite state, no scheduler, no automatic source publication. Next: independent security/model review; UI for versioned historical treasury and alternative comparison; legal/source clearance and actual financial/geospatial acquisition; separate approval for durable operational hosting, backup/restore and scheduled jobs.

### Replay hardening
A local hash chain by itself does not establish provenance. Every audit and append now reconstructs stored snapshots from the exact pinned accepted evidence for their cutoff and refuses self-consistent fabricated snapshots. All four actual ledger perimeters must be present, with null balances and zero actual postings. This detects evidence substitutions even if a privileged writer recomputes the event hash; it still cannot detect a fully valid alternate history, wholesale deletion, or rollback without a separately trusted external checkpoint. The schema and existing record identities are unchanged. Independent security review and backup/restore remain outstanding.
