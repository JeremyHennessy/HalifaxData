# Historical procurement workspace

This additive, optional government preview reads the existing independently accepted October 28, 2026 tender projection, not a government source endpoint. Exact index SHA-256 and receipt SHA-256 are pinned; every one of the 34 retained shards must pass its original size, hash and schema checks before any results appear. The existing accepted watchdog data, application and publisher are unchanged. The loader uses sequential bounded artifact reads and never refreshes the publisher. Counts are independently calculated from the 33,670-row exact verified artifact.

| Exact publisher label | Observations | Distinct tender strings | Repeated strings | Reported zero amounts | Nonsequential complete date triples |
| --- | ---: | ---: | ---: | ---: | ---: |
| Halifax Regional Municipality (HRM) | 3880 | 3880 | 0 | 0 | 36 |
| Halifax Regional Municipality | 993 | 847 | 84 | 263 | 0 |
| Halifax Water | 661 | 615 | 20 | 7 | 5 |

All three selected groups have distinct observed source row IDs and no shared tender strings across the exact labels. The older HRM label has reported award dates 2010-07-10 through 2023-01-27; the other HRM label has 2023-02-10 through 2026-10-06. This is a source-label/date-range observation, not proof of an organizational transition or entity crosswalk. Halifax Water is separate. The 2026 rows are a partial calendar-year snapshot. The older HRM label has one reported negative amount. Zeroes and repeated strings are not inferred nonawards, invalid awards, double payment, misconduct or losses. Date-order checks compare only the three source-reported calendar fields, and are not service-cycle validation.

The UI provides exact-label and reported award-year filtering, paginated original source rows, distinct-string counts, amount presence/sign and date-sequence diagnostics. Category flags may overlap; no count is represented as a distinct executed contract. The data projection includes RFIs, excludes cancelled and multiple-vendor tenders, and is not a complete procurement universe. Currency, tax, unit/total basis, payment, contract identity, and current procurement workload remain unestablished. No amount totals, district allocations, vendor joins, new source access, model promotion, actual ledger posting, release or operational action. This is historical analytical access, not operational data acquisition or independent new source admission.

Run node --test tests/government-procurement.test.mjs with exact retained repository files. Browser tests cover desktop/mobile label/year pagination and missing-final-shard failure. Full CI and visual review required before candidate acceptance.
