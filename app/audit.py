"""Conservative, evidence-backed password policy audit prototype."""
import re
from typing import TypedDict

RULE = re.compile(r"\bpasswords?\s+(?:must\s+(?:contain|have|be)|require(?:s)?|shall\s+(?:contain|have))\s+(?:at least\s+)?(\d{1,3})\s+characters?\b", re.I)

class AuditState(TypedDict, total=False):
    evidence: list[dict]
    minimum: int
    findings: list[dict]

def inspect(state: AuditState) -> dict:
    matches = []
    for row in state["evidence"]:
        for match in RULE.finditer(row["content"]):
            value = int(match.group(1))
            if 1 <= value <= 256:
                matches.append({"id": row["id"], "title": row["title"], "page": row["page"],
                                "quote": match.group(), "minimum": value})
    findings = []
    if not matches:
        findings.append({"kind": "insufficient_evidence", "severity": "unknown",
                         "evidence": [], "message": "No supported numeric password requirement was retrieved."})
    else:
        if len({m["minimum"] for m in matches}) > 1:
            findings.append({"kind": "inconsistent_minimums", "severity": "review",
                             "evidence": matches, "message": "Different stated minimums require scope and precedence review; they are not necessarily contradictory."})
        below = [m for m in matches if m["minimum"] < state["minimum"]]
        if below:
            findings.append({"kind": "below_configured_minimum", "severity": "review",
                             "evidence": below, "message": "Stated minimum is below the user-configured benchmark; applicability requires review."})
    return {"findings": findings}

def verify(state: AuditState) -> dict:
    sources = {row["id"]: row for row in state["evidence"]}
    verified = []
    for finding in state["findings"]:
        valid = all(c["id"] in sources and c["quote"] in sources[c["id"]]["content"]
                    and c["page"] == sources[c["id"]]["page"]
                    and c["title"] == sources[c["id"]]["title"] for c in finding["evidence"])
        if valid:
            verified.append(dict(finding, review_status="pending"))
    return {"findings": verified}

def workflow():
    from langgraph.graph import StateGraph, START, END
    graph = StateGraph(AuditState)
    graph.add_node("inspect", inspect)
    graph.add_node("verify", verify)
    graph.add_edge(START, "inspect")
    graph.add_edge("inspect", "verify")
    graph.add_edge("verify", END)
    return graph.compile()
