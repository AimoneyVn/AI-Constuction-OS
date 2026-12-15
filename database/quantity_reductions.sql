-- Fresh schema. WITHOUT ROWID prevents implicit rowid conflicts bypassing identity guards.
-- Optional V0.2 extension: apply after schema_v02.sql.
-- Negative approved variations reduce the eligibility ceiling, never factual execution.
CREATE TABLE approved_quantity_reduction(
 id TEXT PRIMARY KEY NOT NULL CHECK(typeof(id)='text' AND length(trim(id,char(9,10,11,12,13,32,160)))>0 AND instr(id,char(0))=0),
 boq_id TEXT NOT NULL REFERENCES boq(id),
 change_id TEXT NOT NULL REFERENCES change_request(id),
 qty INTEGER NOT NULL CHECK(typeof(qty)='integer' AND qty>0),
 approval_ref TEXT NOT NULL CHECK(typeof(approval_ref)='text' AND length(trim(approval_ref,char(9,10,11,12,13,32,160)))>0 AND instr(approval_ref,char(0))=0),
 UNIQUE(boq_id,change_id)
) WITHOUT ROWID;
CREATE TRIGGER reduction_guard BEFORE INSERT ON approved_quantity_reduction BEGIN
 SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM change_request c JOIN contract k ON k.project_id=c.project_id JOIN boq b ON b.contract_id=k.id WHERE c.id=NEW.change_id AND c.status='approved' AND b.id=NEW.boq_id) THEN RAISE(ABORT,'reduction not approved for project') END;
 SELECT CASE WHEN EXISTS(SELECT 1 FROM approved_quantity_variation WHERE boq_id=NEW.boq_id AND change_id=NEW.change_id) THEN RAISE(ABORT,'duplicate change direction') END;
 SELECT CASE WHEN NEW.qty + COALESCE((SELECT SUM(qty) FROM approved_quantity_reduction WHERE boq_id=NEW.boq_id),0) + COALESCE((SELECT SUM(e.qty) FROM event e JOIN scope s ON s.id=e.scope_id WHERE s.boq_id=NEW.boq_id AND e.kind='eligible'),0) > (SELECT quantity FROM boq WHERE id=NEW.boq_id)+COALESCE((SELECT SUM(qty) FROM approved_quantity_variation WHERE boq_id=NEW.boq_id),0) THEN RAISE(ABORT,'reduction below existing eligibility') END;
END;
CREATE TRIGGER variation_direction_guard BEFORE INSERT ON approved_quantity_variation WHEN EXISTS(SELECT 1 FROM approved_quantity_reduction WHERE boq_id=NEW.boq_id AND change_id=NEW.change_id) BEGIN SELECT RAISE(ABORT,'duplicate change direction'); END;
CREATE TRIGGER reduction_no_update BEFORE UPDATE ON approved_quantity_reduction BEGIN SELECT RAISE(ABORT,'immutable reduction'); END;
CREATE TRIGGER reduction_no_delete BEFORE DELETE ON approved_quantity_reduction BEGIN SELECT RAISE(ABORT,'immutable reduction'); END;
CREATE TRIGGER reduction_change_lock BEFORE UPDATE ON change_request WHEN EXISTS(SELECT 1 FROM approved_quantity_reduction WHERE change_id=OLD.id) BEGIN SELECT RAISE(ABORT,'referenced reduction change immutable'); END;
CREATE TRIGGER eligibility_reduced_ceiling BEFORE INSERT ON event WHEN NEW.kind='eligible' BEGIN
 SELECT CASE WHEN NEW.qty + COALESCE((SELECT SUM(e.qty) FROM event e JOIN scope s ON s.id=e.scope_id WHERE e.kind='eligible' AND s.boq_id=(SELECT boq_id FROM scope WHERE id=NEW.scope_id)),0) >
 (SELECT b.quantity + COALESCE((SELECT SUM(v.qty) FROM approved_quantity_variation v WHERE v.boq_id=b.id),0) - COALESCE((SELECT SUM(v.qty) FROM approved_quantity_reduction v WHERE v.boq_id=b.id),0) FROM boq b JOIN scope s ON s.boq_id=b.id WHERE s.id=NEW.scope_id)
 THEN RAISE(ABORT,'eligibility exceeds contract ceiling (after reductions)') END;
END;

CREATE TRIGGER reduction_no_replace BEFORE INSERT ON approved_quantity_reduction WHEN EXISTS(SELECT 1 FROM approved_quantity_reduction WHERE id=NEW.id OR (boq_id=NEW.boq_id AND change_id=NEW.change_id)) BEGIN SELECT RAISE(ABORT,'immutable reduction identity'); END;
