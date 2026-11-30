# Mobility feasibility bounds — offline development

Historical 2024/25 conventional-bus on-time timepoint reporting (71% actual vs 85% staff-reported target; 14 percentage points) is preserved only through the exact admitted historical snapshot and source evidence IDs. Its denominator is unknown. No trip, ridership, person, current performance, cause or financial exposure is inferred.

The model accepts a completely separate assumed observation denominator, assumed on-time numerator, explicit target in basis points, assumed CAD-cent budget, assumed cost per attempt and maximum attempt capacity. It compares zero, half and full additional budget envelopes. Attempt opportunities are bounded by the late-observation count, staff capacity and affordable unit count. Conditional best case corrects one late observation per opportunity; zero-effect case corrects none; both assume a fixed denominator and no deterioration. Exact integer target ceilings and fraction endpoints avoid float rounding. Neither endpoint is a probability, estimate, operational plan or prediction. The model never assumes that 71% of an arbitrary synthetic denominator represents Halifax's historical counts.

No policy selection, actual ledger postings, acquisition, schedule, dispatch, financial commitment, service change or publication. This module is not yet registered in persistent deliberation records or connected to the UI. Construction tests do not validate a causal mobility response. Actual calibration requires independently admitted dated route/timepoint exposures, definitions, intervention results, costs, capacities and held-out evaluation. Both authority modes remain blocked pending independent review.

Run from root: python3 -m unittest discover -s tests -p test_government_mobility.py.
