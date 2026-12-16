# V0.2 data prototype
Fresh SQLite schema, not a migration. Integer scaled quantities per BOQ. Scope ledger enforces executed >= accepted >= eligible >= allocated; immutable events. Supports locations, packages, batches, revisions, interfaces, change requests and hidden-work evidence references. Limitations: spatial overlap, contract ceilings, correction events, approval authority, payment periods, migrations and production concurrency remain pending. Evidence references do not establish authenticity. Synthetic data only.
 
## Project boundaries
Insert triggers reject cross-project location parents, batch locations/revisions, BOQ links and interface links. Ownership links and BOQ units/scales cannot be changed in place. This is a fresh-schema change, not an existing database migration. Foreign keys must be enabled on every connection. Direct database administration and historical corrections remain outside this prototype.

## Contract eligibility ceiling
Eligibility totals across all scopes of a BOQ cannot exceed its immutable baseline plus recorded positive approved variations. Execution and acceptance may exceed baseline to preserve factual records. Variations require an existing approved same-project change and nonblank approval reference; one entry per change and BOQ. Referenced changes and variation entries are immutable. Approval status and references are externally supplied, not authenticated by this prototype. Negative variations, reversals, payment periods, spatial overlap and migration remain unsupported. This ceiling is a conservative prototype policy, not a universal contractual rule.

## Ledger hardening
BEFORE INSERT guards reject duplicate event IDs and variation IDs or business keys, including INSERT OR REPLACE with recursive triggers disabled. The reduction extension has an equivalent guard. Existing databases need a migration; this change applies to fresh schema loads. Foreign keys must still be enabled per connection.

## BOQ integrity
Scale and baseline quantity must have SQLite integer storage after affinity conversion. Zero baseline is permitted; scale must be positive. Duplicate or NULL BOQ identities are rejected before conflict resolution, including replacement with recursive triggers disabled. Fresh schema only; no migration or approval authority is provided.

## Ownership replacement protection
Fresh-schema insert guards reject NULL or duplicate identities for locations, contracts, revisions, packages, batches, scopes, interfaces and change requests before SQLite conflict resolution, even with recursive triggers disabled. Use permitted UPDATE operations for mutable fields. This does not migrate existing databases or authenticate approvals.

## Project and concealed-work identity
Fresh-schema guards reject duplicate or NULL project and hidden-work IDs, including replacement with recursive triggers disabled. Project IDs and hidden-work scope ownership are immutable, as are change-request IDs and project ownership even before a variation references them. Ordinary permitted field updates remain available; this does not authenticate evidence or review references, prevent all historical deletions, or migrate existing databases.
