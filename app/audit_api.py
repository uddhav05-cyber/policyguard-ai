import json
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from app.main import tenant, db
from app.rag_api import index
from app.rag import PgIndex
from app.audit import workflow

router = APIRouter(prefix="/v2")

class AuditRequest(BaseModel):
    minimum: int = Field(ge=1, le=256)

class Review(BaseModel):
    decision: Literal["accepted", "dismissed"]
    note: str = Field(min_length=1, max_length=1000)

def schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS audit_runs (
        id TEXT PRIMARY KEY, tenant TEXT NOT NULL, result TEXT NOT NULL)""")

@router.post("/audits")
def audit(req: AuditRequest, org: str = Depends(tenant), store: PgIndex = Depends(index)):
    evidence = store.search(org, "password minimum characters", limit=20)
    result = workflow().invoke({"evidence": evidence, "minimum": req.minimum})
    findings = [dict(f, id=str(uuid.uuid4())) for f in result["findings"]]
    record = {"id": str(uuid.uuid4()), "minimum": req.minimum, "findings": findings,
              "status": "review_required" if findings else "no_findings_in_retrieved_scope", "scope": "retrieved numeric password statements only"}
    with db() as conn:
        schema(conn)
        conn.execute("INSERT INTO audit_runs VALUES (?,?,?)", (record["id"], org, json.dumps(record)))
    return record

@router.get("/audits/{audit_id}")
def get_audit(audit_id: str, org: str = Depends(tenant)):
    with db() as conn:
        schema(conn)
        row = conn.execute("SELECT result FROM audit_runs WHERE id=? AND tenant=?", (audit_id, org)).fetchone()
        if not row:
            raise HTTPException(404, "Audit not found")
        return json.loads(row["result"])

@router.patch("/audits/{audit_id}/findings/{finding_id}")
def review(audit_id: str, finding_id: str, req: Review, org: str = Depends(tenant)):
    with db() as conn:
        schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT result FROM audit_runs WHERE id=? AND tenant=?", (audit_id, org)).fetchone()
        if not row:
            raise HTTPException(404, "Audit not found")
        record = json.loads(row["result"])
        finding = next((f for f in record["findings"] if f["id"] == finding_id), None)
        if not finding:
            raise HTTPException(404, "Finding not found")
        if finding["review_status"] != "pending":
            raise HTTPException(409, "Already reviewed")
        finding.update(review_status=req.decision, review_note=req.note)
        if all(f["review_status"] != "pending" for f in record["findings"]):
            record["status"] = "reviewed"
        conn.execute("UPDATE audit_runs SET result=? WHERE id=? AND tenant=?", (json.dumps(record), audit_id, org))
    return finding
