# Approved quantity reductions — V0.2 extension
Apply database/quantity_reductions.sql once after schema_v02.sql, with foreign keys enabled. Approved same-project reductions are immutable positive magnitudes subtracted from the eligibility ceiling. A change cannot increase and decrease the same BOQ simultaneously. Reject reductions below existing eligibility; factual execution and acceptance remain unchanged. This is an optional extension, not an automatic migration or authenticated approval workflow. Corrections/reversals are still needed before accepting reductions below previously eligible quantities. Synthetic tests only.

## Error compatibility
The reduced ceiling trigger retains the `contract ceiling` error substring used by the base schema. Regression coverage checks both rejection and unchanged eligibility balance. This does not relax the ceiling or change approved quantities.
