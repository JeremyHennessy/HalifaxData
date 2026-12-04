# HalifaxData — independent municipal intelligence and experimental government

HalifaxData is an independent research and decision-support institution for Halifax Regional Municipality, Nova Scotia, not an official municipal service. Its purpose is to help residents and municipal decision-makers understand the city, assess alternatives and test whether proposed policies can improve measurable outcomes. The original watchdog and fiscal accountability work remains an essential evidence foundation.

**Public application:** [Municipal workbench](https://jeremyhennessy.github.io/HalifaxData/cityos/) · [Original evidence archive](https://jeremyhennessy.github.io/HalifaxData/watchdog.html)

## Mission

Maintain a trustworthy, dated picture of real Halifax; integrate permitted municipal finances, services, infrastructure, planning, transport, community engagement and Council decisions; then operate a persistent, explicitly hypothetical municipal government with transparent choices, budgets, delivery, evaluation and independent assurance.

- **Real Halifax:** attributable observations, official decisions, reported context and explicit unknowns. Budget, authorization, award, payment and delivered outcome are different stages.
- **AI Halifax:** simulated decisions and state transitions under published authority, resource and model assumptions. No real authority, public spending or binding actions.
- **Compare:** meaningful like-for-like comparisons only; otherwise explain incompatible scopes and missing evidence. No claim of superior government without validated results.

The intended public outputs are a concise current intelligence briefing, source-linked council decision briefs, balanced costed alternatives, validated mobility and capital studies, community issue-to-response records, and independently reproducible implementation and reassessment. These are objectives, not assertions of completed features, municipal endorsement or continuous operations.

## Start here

- [Agent operating instructions](AGENTS.md)
- [Current execution guide](docs/NEXT_EXECUTION_GUIDE.md) — workstreams W01–W10, resident journeys and exact continuation checkpoints.
- [Council-grade execution supplement](docs/COUNCIL_GRADE_EXECUTION_GUIDE.md) — C0–C7, decision-readiness and evidence requirements.
- [Living master requirements register](docs/MASTER_EXECUTION_MANDATE.md) — dated acceptance evidence and outstanding work.
- [Controlling owner mandate](docs/PRODUCT-TRANSFORMATION-MANDATE-2026-12-02.md)

Current repository, candidate, production and source states may differ; read the living register and verify actual release receipts. The implementation notes below describe retained historical capabilities and their original limits. They are not a current completeness inventory or a claim that collection is active.

## Evidence principles

- Keep budget, authority, award, invoice, payment, expense and final cost distinct.
- Preserve source locators, time periods, accounting bases and limitations.
- Never invent joins from similar names, dates or amounts.
- Treat unavailable evidence as unknown, not zero or proof of absence.
- Keep unreviewed consequential allegations out of public bundles.
- Review competing explanations, corrections and official responses.
- Protect personal, patient and complainant information.

## Development

The public application uses native JavaScript modules and CSS. The offline publisher uses Python's standard library. No paid service, AI API or account credential is required.

- `npm ci` installs the test dependency.
- `npm test` runs deterministic evidence/model tests.
- `npm run build` creates a strict public-file allowlist in `dist/`.
- `python3 -m http.server 4173 --directory dist` serves the built site.
- `npm run test:browser` exercises the public routes against that server.

Original raw captures and private investigations must remain outside this repository. CI must pass before deployment. A local build is not a verified live release.

## Retained original watchdog scope (historical roadmap)

Investigation and case review; financial reconciliation; procurement and vendor evidence; government decisions; district representation; provincial healthcare and public-service investigations. These remain valuable evidence capabilities within the expanded municipal-government mandate. Current experimental government coverage and qualification are recorded in the living execution guide, not inferred from this historical roadmap.

## Exact-reference coverage and procurement context

The Sources page has a separately reviewed, frozen **2026-10-28 12:34:39 UTC** reconciliation: 139 original references, 121 distinct URLs, four exact URLs with reviewed subsets and three with retained capture evidence. These are not live completeness measures, working integrations or a proportion of government data. Publisher-family documents are listed separately; the existing application collection directory remains independent.

An optional procurement methodology annotation preserves the captured 33,670 observations and explains recurring identifiers and the generic awarded-amount field, including a short reviewed surplus-sale description. It does not deduplicate records, establish expenditure, assign vendor risk or add an evidence collection. Both artifacts and their independent receipts are admitted by exact SHA-256 at build and runtime. The methodology also verifies its exact tender-index target. Optional context failures do not block the underlying collection directory or tender explorer.

## Halifax Water historical project evidence

The Water explorer is one grouped collection: six page-39 project closeouts from a September 2024 staff report, with ten source-reported regulatory references. Costs are cumulative through March 31, 2024, not annual cash payments. Source budgets, signed differences, six blank Over Budget cells and Burnside’s explicit zero remain distinct. Two selected-subset narrative reconciliations do not add money or records. Completion is staff-reported, not independently inspected.

One optional original M10687 approval context is tied to Churchill Drive project 300003121 by exact reported matter and approval date. Version 2 adds reviewed public H-1/H-2 clarification and preserves version 1 for provenance. The 8,825,000 original estimate/funding plan is not reconciled to the later 9,805,000 report budget; no cross-stage overrun or payment calculation is made. Percentage bases and total rounding are labelled arithmetic inferences. No raw letters, signatures, contacts or package facsimiles are published. The optional context adds no project, regulatory-reference or collection count.

### Additional original Water approval contexts

Cowie Hill and Akerley now have separately reviewed, optional original-decision contexts on their existing project rows. Cowie’s explicit original/additional-funding chain reproduces an inclusive revised total, numerically matching the later staff budget without asserting complete accounting reconciliation. Akerley preserves the report’s Design Work label, the broader rehabilitation approval and a later budget of unreconciled scope. Each context independently verifies its exact parent bytes, project number, matter references, dates and receipt. Failure of one cannot suppress the others or the six-row report. No project, regulatory-reference or collection count is added.

### Richmond organization register
`#/richmond-register` presents the independently reviewed 85 organization-role entries from the County of Richmond’s January 2026 register—not Halifax, all register rows or cleared payments. Exact source labels/identifiers, four source sections, date filters, 20-row pagination, entry locators and review-bound JSON export preserve source scope. The fixed $482,855.06 source-dollar face-amount sum appears only in an explicitly bounded evidence disclosure; arithmetic uses integer cents, not floating-point totals. Personal, redacted and unreviewed labels remain excluded. The independent receipt/artifact are byte-pinned; optional failure does not disable other collections.

Hosted collection-failure checks use `tests/reviewed-count.mjs`, an explicit validated release baseline, rather than scattered literal totals. The homepage additionally asserts its independently fixed expected label, so a wrong manifest and wrong page cannot validate one another.
## Offline pipeline foundation (inactive)

`pipeline/foundation` adds reviewed historical arithmetic checks, retained robots-policy matching and a disabled candidate collector. Its 157 offline tests are included explicitly in `npm test`. No scheduler, source fetch, public finding or new collection is activated. The public build allowlist is unchanged; package fixtures, generated reports and runtime state must stay outside `dist`. See `docs/OFFLINE-PIPELINE-FOUNDATION.md`.

## Separate health-source views
`#/health-spending` defaults to 435 historical province-wide physician payment category/year observations. Original year/category labels, signed decimals, six negative values and 63 explicit zeroes remain intact. Currency, category overlap and cash/accrual basis are unestablished: no dollar symbol, totals, shares, trends, recipient matching or invented period dates.

A separate NS Health view contains 78 consolidated statement cells in explicitly stated **CAD thousands**, covering NS Health plus PDDP. Service and expense-type classifications overlap and must not be added. Note24 bridges the budget to the consolidated presentation; actual-minus-budget differences are descriptive, not legal or cash-loss findings. Optional same-statement Note21 context preserves a printed dash and prior blank as nonnumeric even though six current-year components sum to zero. The two source collections have independent exact artifact/receipt gates; Note21 adds no collection or source count. No offline refresh is activated. Wrapped mobile bodies/tabs, exact accessible select names, raw-source-hash fixtures, export and isolated-failure journeys are required release checks.

## Separate HRM audit follow-up
`#/audits?view=hrm` adds one separately reviewed collection: 32 historical recommendation-status rows from three named 2024 Halifax Regional Municipality audits. The October 2026 follow-up reports 14 completed (44% as printed), with each audit’s original counts, rounded percentages and recommendation locators retained. These recommendation identities are not combined with the provincial collection’s organization/audit rows.

The report month, September 11 letter, September summary graphic, and November 11 retrieval/review are distinct. The status observation as-of remains unknown. The report provides limited assurance, lower than an audit; no current completion, financial loss, legal breach or personal wrongdoing is inferred. Only attributed numeric status facts and short source identifiers are republished, not recommendation prose, PDFs, images, signatures or contacts. Exact artifact and independent receipt bytes are pinned at build and runtime. The optional source fails independently; filters, JSON export, source switching and mobile evidence layout have dedicated release checks. No source fetch or refresh is activated.

### Separate annual audit performance context
The HRM follow-up view includes optional, independently reviewed context from the Auditor General's 2025–26 annual report: 70% implemented after 18 months against that report's 80% target. It is explicitly separate from the October 2026 three-audit snapshot; no cross-cohort trend or action-plan result is inferred. The denominator and precise status date remain unknown. Exact context/receipt pins, isolated failure handling, separate evidence export and mobile/browser checks preserve the existing collection count.

### HRM facility-assessment evidence

The independently reviewed [facility assessment explorer](docs/HRM-FACILITIES.md) adds a 24th collection at `#/hrm-facilities`: nine source-category rows, two separate historical assessment groups, unknown table observation date and attributed management context. Search, group filters, three reading depths and source-bound JSON export preserve the limits; no combined total, denominator, current safety claim or new refresh job is introduced.

### HRM winter-operations evidence

The independently reviewed [winter-operations explorer](docs/HRM-WINTER-OPERATIONS.md) adds a 25th collection at `#/hrm-winter`: two historical cost/event summaries and five separate contractor-report sample categories. In-house costs remain unknown, source-dollar millions retain their reported precision, and each report category keeps its own denominator. Search, group filters, source-bound export and original-page locators preserve the difference between cost coverage, document receipt and actual service performance. No current-service claim, combined compliance rate, cost-per-event comparison or source refresh is introduced.

### Browse existing evidence by topic

`#/find` groups the existing reviewed directory into six overlapping navigation topics, with collection-only shortcuts, combined filters and shareable URLs. Counts follow available accepted collections; they are not source-record totals. Collection cards show accepted review receipts and distinguish review dates from source periods/current status. The 26 collections and 29 foundation financial descriptions retain their exact identities and evidence limits. See [evidence directory](docs/EVIDENCE-FINDER.md).

### Check collection readiness without fetching

`npm run collection:readiness` explains why ingestion remains inactive, verifies the checked repository boundaries and baseline provenance, and surfaces retained access-hold statements. Missing private state is never treated as clearance. A successful diagnostic does not authorize collection or publication. See [collection readiness](docs/COLLECTION-READINESS.md) for the separate operational requirements.

### Rehearse private state inventories

`npm run collection:migration-plan` prepares a non-authorizing offline review plan. Explicit frozen private snapshots can be inventoried without writing state; conflicting versions, retained holds and incomplete histories remain unresolved. No history, durable destination or collector is created. See [private-state migration preparation](docs/COLLECTION-STATE-MIGRATION.md).

### Keyboard skip navigation

The global “Skip to content” link focuses and scrolls the current main region without replacing the hash route. Active filters, evidence depth, browser history and in-flight evidence requests remain intact. The handler is installed before evidence loading. Synthetic tests cover repeated activation and the startup binding; the browser suite covers keyboard focus, subsequent Tab navigation, Back/Forward and activation during an interrupted response at each supported viewport.

### Historical Halifax Transit service evidence

The independently reviewed [Transit service explorer](docs/TRANSIT-SERVICE.md) adds a 26th collection at `#/transit`: seven annual on-time percentages and ten Access-A-Bus category/year counts. The 2024/25 result of 71% against an 85% target is shown as a descriptive 14 percentage-point gap. Observed timepoints are not complete trips; booking categories remain separate and incompletely defined. Historical staff reporting is not an independent audit or current service assessment. Search, year/group filters, source-bound JSON export, independent exact-byte admission and isolated-failure tests preserve these limits without activating collection.

### Share an applied evidence view

“Share this view” copies the current route, applied filters and reading depth, with a selectable address when automatic clipboard access is unavailable. Closing it preserves the view and history. The panel distinguishes a view link from a frozen evidence snapshot and points to reviewed downloads/receipts where provided. No third-party share service or source collection is activated. See [view sharing](docs/SHARE-VIEWS.md).

### Trace Transit revenue plans and reported results

The optional [Transit financial context](docs/TRANSIT-FINANCE.md) compares four 2024/25 actual/planned revenue pairs and preserves five separate cost/recovery measures from the already retained annual report. The reported overall revenue is 554,193 source dollars above plan, not profit or available cash. A one-dollar component-total difference is disclosed without correction or allegation. Original relative changes, rounded inputs, overlapping scopes and unknown expense/denominator/accounting bases remain explicit. Exact independent context/receipt and parent gates, filtered export and isolated-failure checks preserve the 26 collections and inactive collector.
