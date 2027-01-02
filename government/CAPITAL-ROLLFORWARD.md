# Historical capital roll-forward diagnostic

Offline successor only. Uses the retained independently reviewed municipal capital projection and exact receipt, selecting the source-local Halifax Regional Municipality row at PDF page 46 / printed page 40, table 3.6.1, row 2. No source requests, new admission, cross-source entity join or publication.

Run from repository root:

    python3 government/capital_rollforward.py
    python3 -m unittest discover -s tests -p test_government_capital_rollforward.py

Three source-number identities are checked: opening gross cost plus additions and signed disposals/write-downs against closing gross cost; opening accumulated amortization plus annual amortization and signed adjustments/disposals against closing accumulated amortization; closing gross cost less closing accumulated amortization against net book value. Source dates and stock/movement distinctions must match the exact row. Every residual is retained, never silently corrected.

All three reconcile exactly on the 2021–2022 historical row. Currency and monetary multiplier remain unknown, so these numbers are NOT stated as CAD or converted to cents. The original review covers the retained projection, not an audit opinion on the municipality. This is not current asset valuation, cash, maintenance backlog, useful life, condition, replacement cost, funding available or evidence of an intervention outcome. No asset condition is inferred from amortization. No real ledger entry is made.

The original evidence and public watchdog are unchanged. Current asset-register identity, condition inspections, service capacity, fiscal statement scope and actual current balances require separately qualified evidence. Exact source and receipt pins are necessary, not sufficient, for those admissions. Independent model review and successor integration verification remain required.
