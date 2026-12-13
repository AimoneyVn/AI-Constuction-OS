PRAGMA foreign_keys=ON;
CREATE TABLE project(id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE boq(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), unit TEXT NOT NULL, contract_qty INTEGER NOT NULL CHECK(contract_qty>=0));
CREATE TABLE drawing_revision(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), source_ref TEXT NOT NULL, revision TEXT NOT NULL);
CREATE TABLE work_batch(id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(id), scope_ref TEXT NOT NULL, revision_id TEXT REFERENCES drawing_revision(id));
CREATE TABLE quantity_event(id TEXT PRIMARY KEY, boq_id TEXT NOT NULL REFERENCES boq(id), batch_id TEXT REFERENCES work_batch(id), kind TEXT NOT NULL CHECK(kind IN ('executed','accepted','allocated')), qty INTEGER NOT NULL CHECK(qty>0), evidence_ref TEXT NOT NULL);
-- Integer quantities are scaled units; scale and transactional constraints remain to be implemented. Prototype only.
