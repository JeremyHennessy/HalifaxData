# Candidate district vintage selection

Offline development only. The original structural validator checks supplied
polygonal bytes; this separate temporal diagnostic prevents choosing a district
vintage simply because a number or name matches. It selects at most one
caller-supplied candidate metadata record covering the full observation period
[start, end), visible by the explicit as-of date. Dates have calendar-day
precision; knownAt must be a conservative availability date established outside
this module. Null effective endpoints are unknown, not infinite. Any possibly
intersecting candidate with unknown timing blocks selection, and any multiple
known intersecting versions block it (including adjacent versions within one
observation interval). Future-known candidates are excluded. Candidate IDs bind
the supplied dates and geometry/metadata hash strings, not authenticated bytes.

No geometries, official effective dates, authenticated metadata, completeness
of history, crosswalks, district identity links, geography admission or actual
observations are established. No source request, collection activation,
publication or decision authorization. All fixtures are synthetic; no real
district dates are assumed. A qualified dated geometry and independently
reviewed boundary crosswalk are still needed before district aggregation.
Existing structural validator and watchdog remain unchanged.

Run python3 -m unittest discover -s tests -p test_government_district_time.py.
