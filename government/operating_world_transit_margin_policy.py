"""Versioned synthetic transit correction policy; no actual authority or budget transfer."""
VERSION = "transit-threshold-margin-v2"
BASIS = 10000


def ceil_div(n, d):
    return (n + d - 1) // d


def choose_attempts(observed, target, capacity, margin_loss):
    """Minimal attempts preserving max-capacity target reachability and worst-case margin.

    All counts are integral on-time equivalents. No later effectiveness is an input.
    A margin limit is an explicit experimental constraint, not a municipal preference.
    """
    if any(type(v) is not int for v in (observed, target, capacity, margin_loss)):
        raise ValueError("Integral synthetic policy inputs required")
    if not (0 <= observed <= BASIS and 0 <= target <= BASIS and
            0 <= capacity <= BASIS-observed and 0 <= margin_loss <= BASIS):
        raise ValueError("Synthetic policy inputs outside denominator")
    gap = max(0, target-observed)
    threshold = ceil_div(BASIS*gap, capacity) if 0 < gap <= capacity else None
    minimum = ceil_div(BASIS*gap, threshold) if threshold is not None else 0
    attempts = max(minimum, capacity-margin_loss)
    return {"schemaVersion": VERSION, "additionalAttempts": attempts,
            "remainingAttemptCapacity": capacity, "marginLossLimit": margin_loss,
            "maximumPossibleServiceLoss": capacity-attempts,
            "minimumTargetPreservingAttempts": minimum,
            "minimumEffectiveBasisPointsForMaximum": threshold}
