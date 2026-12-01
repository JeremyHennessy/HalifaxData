# Diagnostic only — live CityOS smoke

Never merge this branch. Run only after the actual main deployment confirms the expected commit bdab0f21572fcb5b0b53ad67f033322b2795783f. New isolated read-only workflow does not modify the production workflow or deploy. It checks the same live release manifest before and after, exact 23 entry/code asset hashes, actual public default, synthetic policy arithmetic and preserved legacy routes at 360/768/1440. No publisher transport, private data, external services or writes. The main deployment workflow remains the all-asset release verification gate.
