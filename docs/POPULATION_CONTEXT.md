# Qualified demographic context in private city-state history

This extension binds a specific previously qualified Statistics Canada population acquisition to a v1 historical city snapshot. It preserves the old snapshot and simulation IDs. Every append and audit replays the exact retained source bytes, selected reservation/outcome and source-qualified values. Capture dates and observation dates stay separate; the identity excludes the mutable latest archive head. New acquisitions do not rewrite the older context. Records use the existing append-only proposal envelope with decision status not_a_decision, and cannot establish current population, district allocation, authority, payment or a forecast.

Read-only inspection: python -m government.population_context --cutoff 2026-12-02

Persistent local use: create a snapshot with the existing city-state CLI on an explicit private database outside the checkout. Then run python -m government.population_context --db /private/path/simulation.sqlite --snapshot-id EXACT_ID [--attempt-id EXACT_ATTEMPT_ID]. Existing private permissions, canonical replay and event-chain checks apply. No new source requests and no automatic production private database or scheduler are introduced. The private history summary exposes the context record schema and ID, not private record bodies.

The qualified public population history already has a native Territory workspace; this is a new canonical persistence and temporal-replay link, not a replacement for its UI or a claim of a completed city entity graph.
