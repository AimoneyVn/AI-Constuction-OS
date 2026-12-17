-- Fresh schema. WITHOUT ROWID prevents implicit rowid conflicts bypassing identity guards.
PRAGMA foreign_keys=ON;
CREATE TABLE project(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),name TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE location(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),parent_id TEXT REFERENCES location(id),name TEXT NOT NULL,UNIQUE(project_id,id)) WITHOUT ROWID;
CREATE TABLE contract(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),kind TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE boq(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),contract_id TEXT NOT NULL REFERENCES contract(id),unit TEXT NOT NULL,scale INTEGER NOT NULL CHECK(typeof(scale)='integer' AND scale>0),quantity INTEGER NOT NULL CHECK(typeof(quantity)='integer' AND quantity>=0)) WITHOUT ROWID;
CREATE TABLE revision(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),source_ref TEXT NOT NULL,version TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE package(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),name TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE batch(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),package_id TEXT NOT NULL REFERENCES package(id),location_id TEXT NOT NULL REFERENCES location(id),revision_id TEXT NOT NULL REFERENCES revision(id)) WITHOUT ROWID;
CREATE TABLE batch_boq(batch_id TEXT NOT NULL REFERENCES batch(id),boq_id TEXT NOT NULL REFERENCES boq(id),PRIMARY KEY(batch_id,boq_id)) WITHOUT ROWID;
CREATE TABLE scope(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),batch_id TEXT NOT NULL,boq_id TEXT NOT NULL,description TEXT NOT NULL,FOREIGN KEY(batch_id,boq_id) REFERENCES batch_boq(batch_id,boq_id)) WITHOUT ROWID;
CREATE TABLE event(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),scope_id TEXT NOT NULL REFERENCES scope(id),kind TEXT NOT NULL CHECK(kind IN ('executed','accepted','eligible','allocated')),qty INTEGER NOT NULL CHECK(typeof(qty)='integer' AND qty>0),evidence TEXT NOT NULL CHECK(typeof(evidence)='text' AND length(trim(evidence,char(9,10,11,12,13,32,160)))>0 AND instr(evidence,char(0))=0)) WITHOUT ROWID;
CREATE TRIGGER event_balance BEFORE INSERT ON event BEGIN
SELECT CASE WHEN NEW.kind='accepted' AND NEW.qty+COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='accepted'),0)>COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='executed'),0) THEN RAISE(ABORT,'acceptance exceeds execution') END;
SELECT CASE WHEN NEW.kind='eligible' AND NEW.qty+COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='eligible'),0)>COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='accepted'),0) THEN RAISE(ABORT,'eligibility exceeds acceptance') END;
SELECT CASE WHEN NEW.kind='allocated' AND NEW.qty+COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='allocated'),0)>COALESCE((SELECT SUM(qty) FROM event WHERE scope_id=NEW.scope_id AND kind='eligible'),0) THEN RAISE(ABORT,'allocation exceeds eligibility') END;
END;
CREATE TRIGGER event_no_update BEFORE UPDATE ON event BEGIN SELECT RAISE(ABORT,'immutable event'); END;
CREATE TRIGGER event_no_delete BEFORE DELETE ON event BEGIN SELECT RAISE(ABORT,'immutable event'); END;
CREATE TABLE change_request(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),description TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected'))) WITHOUT ROWID;
CREATE TABLE interface(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),project_id TEXT NOT NULL REFERENCES project(id),description TEXT NOT NULL,approval_ref TEXT) WITHOUT ROWID;
CREATE TABLE interface_batch(interface_id TEXT NOT NULL REFERENCES interface(id),batch_id TEXT NOT NULL REFERENCES batch(id),PRIMARY KEY(interface_id,batch_id)) WITHOUT ROWID;
CREATE TABLE hidden_work(id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),scope_id TEXT NOT NULL REFERENCES scope(id),evidence_ref TEXT NOT NULL CHECK(typeof(evidence_ref)='text' AND length(trim(evidence_ref,char(9,10,11,12,13,32,160)))>0 AND instr(evidence_ref,char(0))=0),review_ref TEXT CHECK(review_ref IS NULL OR (typeof(review_ref)='text' AND length(trim(review_ref,char(9,10,11,12,13,32,160)))>0 AND instr(review_ref,char(0))=0))) WITHOUT ROWID;

-- V0.2 project boundary guards. Ownership links are immutable in this prototype.
CREATE TRIGGER location_project_insert BEFORE INSERT ON location WHEN NEW.parent_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM location WHERE id=NEW.parent_id AND project_id=NEW.project_id) BEGIN SELECT RAISE(ABORT,'cross-project or missing link'); END;
CREATE TRIGGER batch_project_insert BEFORE INSERT ON batch WHEN NOT EXISTS (SELECT 1 FROM package p JOIN location l ON l.project_id=p.project_id JOIN revision r ON r.project_id=p.project_id WHERE p.id=NEW.package_id AND l.id=NEW.location_id AND r.id=NEW.revision_id) BEGIN SELECT RAISE(ABORT,'cross-project or missing link'); END;
CREATE TRIGGER batch_boq_project_insert BEFORE INSERT ON batch_boq WHEN NOT EXISTS (SELECT 1 FROM batch b JOIN package p ON p.id=b.package_id JOIN contract c ON c.project_id=p.project_id JOIN boq q ON q.contract_id=c.id WHERE b.id=NEW.batch_id AND q.id=NEW.boq_id) BEGIN SELECT RAISE(ABORT,'cross-project or missing link'); END;
CREATE TRIGGER interface_batch_project_insert BEFORE INSERT ON interface_batch WHEN NOT EXISTS (SELECT 1 FROM interface i JOIN package p ON p.project_id=i.project_id JOIN batch b ON b.package_id=p.id WHERE i.id=NEW.interface_id AND b.id=NEW.batch_id) BEGIN SELECT RAISE(ABORT,'cross-project or missing link'); END;
CREATE TRIGGER location_ownership_update BEFORE UPDATE OF id,project_id,parent_id ON location WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id OR NEW.parent_id IS NOT OLD.parent_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER contract_ownership_update BEFORE UPDATE OF id,project_id ON contract WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER boq_ownership_update BEFORE UPDATE OF id,contract_id,scale,unit ON boq WHEN NEW.id IS NOT OLD.id OR NEW.contract_id IS NOT OLD.contract_id OR NEW.scale IS NOT OLD.scale OR NEW.unit IS NOT OLD.unit BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER revision_ownership_update BEFORE UPDATE OF id,project_id ON revision WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER package_ownership_update BEFORE UPDATE OF id,project_id ON package WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER batch_ownership_update BEFORE UPDATE OF id,package_id,location_id,revision_id ON batch WHEN NEW.id IS NOT OLD.id OR NEW.package_id IS NOT OLD.package_id OR NEW.location_id IS NOT OLD.location_id OR NEW.revision_id IS NOT OLD.revision_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER batch_boq_ownership_update BEFORE UPDATE OF batch_id,boq_id ON batch_boq WHEN NEW.batch_id IS NOT OLD.batch_id OR NEW.boq_id IS NOT OLD.boq_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER scope_ownership_update BEFORE UPDATE OF id,batch_id,boq_id ON scope WHEN NEW.id IS NOT OLD.id OR NEW.batch_id IS NOT OLD.batch_id OR NEW.boq_id IS NOT OLD.boq_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER interface_ownership_update BEFORE UPDATE OF id,project_id ON interface WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER interface_batch_ownership_update BEFORE UPDATE OF interface_id,batch_id ON interface_batch WHEN NEW.interface_id IS NOT OLD.interface_id OR NEW.batch_id IS NOT OLD.batch_id BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;

-- Contract ceiling applies to eligibility across all scopes, not physical execution.
CREATE TABLE approved_quantity_variation(
 id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),
 boq_id TEXT NOT NULL REFERENCES boq(id),
 change_id TEXT NOT NULL REFERENCES change_request(id),
 qty INTEGER NOT NULL CHECK(typeof(qty)='integer' AND qty>0),
 approval_ref TEXT NOT NULL CHECK(typeof(approval_ref)='text' AND length(trim(approval_ref,char(9,10,11,12,13,32,160)))>0 AND instr(approval_ref,char(0))=0),
 UNIQUE(boq_id,change_id)
) WITHOUT ROWID;
CREATE TRIGGER variation_guard BEFORE INSERT ON approved_quantity_variation
WHEN NOT EXISTS (SELECT 1 FROM change_request c JOIN contract k ON k.project_id=c.project_id JOIN boq b ON b.contract_id=k.id WHERE c.id=NEW.change_id AND c.status='approved' AND b.id=NEW.boq_id)
BEGIN SELECT RAISE(ABORT,'variation not approved for project'); END;
CREATE TRIGGER variation_no_update BEFORE UPDATE ON approved_quantity_variation BEGIN SELECT RAISE(ABORT,'immutable variation'); END;
CREATE TRIGGER variation_no_delete BEFORE DELETE ON approved_quantity_variation BEGIN SELECT RAISE(ABORT,'immutable variation'); END;
CREATE TRIGGER variation_change_lock BEFORE UPDATE ON change_request WHEN EXISTS(SELECT 1 FROM approved_quantity_variation WHERE change_id=OLD.id) BEGIN SELECT RAISE(ABORT,'referenced approved change is immutable'); END;
CREATE TRIGGER boq_quantity_lock BEFORE UPDATE OF quantity ON boq WHEN NEW.quantity IS NOT OLD.quantity BEGIN SELECT RAISE(ABORT,'baseline quantity immutable'); END;
CREATE TRIGGER eligibility_contract_ceiling BEFORE INSERT ON event WHEN NEW.kind='eligible'
BEGIN
 SELECT CASE WHEN NEW.qty + COALESCE((SELECT SUM(e.qty) FROM event e JOIN scope s ON s.id=e.scope_id WHERE e.kind='eligible' AND s.boq_id=(SELECT boq_id FROM scope WHERE id=NEW.scope_id)),0) >
 (SELECT b.quantity + COALESCE((SELECT SUM(v.qty) FROM approved_quantity_variation v WHERE v.boq_id=b.id),0) FROM boq b JOIN scope s ON s.boq_id=b.id WHERE s.id=NEW.scope_id)
 THEN RAISE(ABORT,'eligibility exceeds contract ceiling') END;
END;

-- Reject replacement before SQLite conflict resolution, even with recursive_triggers off.
CREATE TRIGGER event_no_replace BEFORE INSERT ON event WHEN NEW.id IS NULL OR EXISTS(SELECT 1 FROM event WHERE id=NEW.id) BEGIN SELECT RAISE(ABORT,'immutable event identity'); END;
CREATE TRIGGER variation_no_replace BEFORE INSERT ON approved_quantity_variation WHEN EXISTS(SELECT 1 FROM approved_quantity_variation WHERE id=NEW.id OR (boq_id=NEW.boq_id AND change_id=NEW.change_id)) BEGIN SELECT RAISE(ABORT,'immutable variation identity'); END;

-- REPLACE may silently delete an existing row without invoking DELETE triggers.
-- Reject duplicate identities before conflict resolution. Use UPDATE for editable fields.
CREATE TRIGGER project_no_replace BEFORE INSERT ON project
WHEN EXISTS(SELECT 1 FROM project WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable project identity'); END;
CREATE TRIGGER location_no_replace BEFORE INSERT ON location
WHEN EXISTS(SELECT 1 FROM location WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable location identity'); END;
CREATE TRIGGER contract_no_replace BEFORE INSERT ON contract
WHEN EXISTS(SELECT 1 FROM contract WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable contract identity'); END;
CREATE TRIGGER boq_no_replace BEFORE INSERT ON boq
WHEN EXISTS(SELECT 1 FROM boq WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable boq identity'); END;
CREATE TRIGGER revision_no_replace BEFORE INSERT ON revision
WHEN EXISTS(SELECT 1 FROM revision WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable revision identity'); END;
CREATE TRIGGER package_no_replace BEFORE INSERT ON package
WHEN EXISTS(SELECT 1 FROM package WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable package identity'); END;
CREATE TRIGGER batch_no_replace BEFORE INSERT ON batch
WHEN EXISTS(SELECT 1 FROM batch WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable batch identity'); END;
CREATE TRIGGER scope_no_replace BEFORE INSERT ON scope
WHEN EXISTS(SELECT 1 FROM scope WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable scope identity'); END;
CREATE TRIGGER change_request_no_replace BEFORE INSERT ON change_request
WHEN EXISTS(SELECT 1 FROM change_request WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable change_request identity'); END;
CREATE TRIGGER interface_no_replace BEFORE INSERT ON interface
WHEN EXISTS(SELECT 1 FROM interface WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable interface identity'); END;
CREATE TRIGGER hidden_work_no_replace BEFORE INSERT ON hidden_work
WHEN EXISTS(SELECT 1 FROM hidden_work WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable hidden_work identity'); END;
CREATE TRIGGER project_ownership_update BEFORE UPDATE ON project
WHEN NEW.id IS NOT OLD.id
BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER hidden_work_ownership_update BEFORE UPDATE ON hidden_work
WHEN NEW.id IS NOT OLD.id OR NEW.scope_id IS NOT OLD.scope_id
BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;
CREATE TRIGGER change_request_ownership_update BEFORE UPDATE ON change_request
WHEN NEW.id IS NOT OLD.id OR NEW.project_id IS NOT OLD.project_id
BEGIN SELECT RAISE(ABORT,'immutable ownership link'); END;

-- Reviewed evidence belongs to the original scope. Corrections require a new record.
CREATE TRIGGER hidden_work_review_lock BEFORE UPDATE ON hidden_work
WHEN OLD.review_ref IS NOT NULL
 AND (NEW.evidence_ref IS NOT OLD.evidence_ref OR NEW.review_ref IS NOT OLD.review_ref)
BEGIN SELECT RAISE(ABORT,'immutable reviewed evidence'); END;
CREATE TRIGGER hidden_work_review_delete BEFORE DELETE ON hidden_work
WHEN OLD.review_ref IS NOT NULL
BEGIN SELECT RAISE(ABORT,'immutable reviewed evidence'); END;

-- Preserve drawing provenance once an execution batch references a revision.
CREATE TRIGGER revision_source_lock BEFORE UPDATE OF source_ref,version ON revision
WHEN (NEW.source_ref IS NOT OLD.source_ref OR NEW.version IS NOT OLD.version)
AND EXISTS(SELECT 1 FROM batch WHERE revision_id=OLD.id)
BEGIN SELECT RAISE(ABORT,'referenced revision is immutable'); END;
