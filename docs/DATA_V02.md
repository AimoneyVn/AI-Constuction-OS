# V0.2 data prototype
Fresh SQLite schema, not a migration. Integer scaled quantities per BOQ. Scope ledger enforces executed >= accepted >= eligible >= allocated; immutable events. Supports locations, packages, batches, revisions, interfaces, change requests and hidden-work evidence references. Limitations: spatial overlap, contract ceilings, correction events, approval authority, payment periods, migrations and production concurrency remain pending. Evidence references do not establish authenticity. Synthetic data only.
 
## Project boundaries
Insert triggers reject cross-project location parents, batch locations/revisions, BOQ links and interface links. Ownership links and BOQ units/scales cannot be changed in place. This is a fresh-schema change, not an existing database migration. Foreign keys must be enabled on every connection. Direct database administration and historical corrections remain outside this prototype.
