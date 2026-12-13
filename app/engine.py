"""Workflow decisions, safe investigation and PRD generation."""
import json, uuid
from app import store
from app.ai import reason, heuristic

def _json(value): return json.dumps(value, ensure_ascii=False)

async def create_request(description, requester):
    result = await reason(description)
    rid = str(uuid.uuid4())[:8]
    conversation = [{"role":"user","content":description}]
    conflict = None
    lower = description.lower()
    if any(w in lower for w in ("conflict", "contradict", "stakeholder a", "whereas")) and any(w in lower for w in ("stakeholder", "but", "while", "whereas", "disagree")):
        conflict = {"state":"unresolved","statements":[description],"decision_owner":None,
                    "rule":"Preserve both positions; only an authorised stakeholder can resolve the conflict."}
    context = {"classification":result,"answers":{},"decisions":[],"approvals":[],"conflict":conflict}
    status = "needs_information" if result.get("missing_questions") else "triage"
    title = result.get("title") or description[:90]
    with store.connect() as db:
        ts = store.now()
        db.execute("""INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (rid,title,description,result["category"],result["confidence"],status,requester,
           _json(conversation),_json(context),None,None,ts,ts))
        store.event(db,rid,requester,"request_created",{"classification":result["category"],"confidence":result["confidence"]})
        store.event(db,rid,"agent","classification_explained",{"rationale":result.get("rationale"),"assumptions":result.get("assumptions")})
    if result["category"] == "bug":
        await investigate(rid, "Initial investigation requested")
    elif result["category"] in ("feature","enhancement"):
        await build_prd(rid)
    return store.get_request(rid)

async def reply(rid, message, actor):
    item = store.get_request(rid)
    if not item: return None
    conversation = item["conversation"] + [{"role":"user","content":message}]
    prior = "\n".join(m["content"] for m in conversation)
    result = await reason(item["description"] + "\nAdditional information: " + message, prior)
    context = item["context"]
    old_category = item["category"]
    context["classification"] = result
    if context.get("conflict") and context["conflict"].get("state") == "unresolved":
        context["conflict"]["statements"].append(message)
    elif any(w in message.lower() for w in ("conflict", "contradict", "stakeholder")):
        context["conflict"] = {"state":"unresolved","statements":[message],"decision_owner":None,
                               "rule":"A new statement is recorded alongside prior positions; it does not overwrite them."}
    context["answers"][str(len(conversation))] = message
    context["decisions"].append({"old":old_category,"new":result["category"],"reason":result.get("rationale")})
    status = "needs_information" if result.get("missing_questions") else "triage"
    with store.connect() as db:
        db.execute("UPDATE requests SET category=?,confidence=?,status=?,conversation=?,context=?,updated_at=? WHERE id=?",
          (result["category"],result["confidence"],status,_json(conversation),_json(context),store.now(),rid))
        store.event(db,rid,actor,"context_added",{"message":message})
        if old_category != result["category"]:
            store.event(db,rid,"agent","classification_revisited",{"from":old_category,"to":result["category"],"rationale":result.get("rationale")})
    if result["category"] == "bug": await investigate(rid,"Re-evaluated after new information")
    elif result["category"] in ("feature","enhancement"): await build_prd(rid)
    return store.get_request(rid)

async def investigate(rid, trigger):
    item = store.get_request(rid)
    if not item: return
    text = item["description"] + " " + " ".join(m["content"] for m in item["conversation"])
    evidence = ["Confirm expected vs actual result","Capture timestamp, tenant and affected user/sample IDs",
                "Compare dashboard/API values with the authoritative source of truth",
                "Inspect relevant application logs and API responses using an authorised read-only integration",
                "Check recent deployments, feature flags and configuration changes"]
    if "collection" in text.lower() or "number" in text.lower():
        evidence.insert(2,"Reconcile aggregation window, timezone, filters, late-arriving events and duplicate records")
    investigation = {"trigger":trigger,"expected_behavior":"Needs confirmation from requester",
      "actual_behavior":"Reported symptom; not independently reproduced",
      "evidence_to_collect":evidence,"hypotheses":[
       {"cause":"Metric definition, filters or date-window mismatch","confidence":"medium"},
       {"cause":"Upstream event ingestion delay or duplicate/missing events","confidence":"medium"},
       {"cause":"Aggregation/query regression","confidence":"low"}],
      "reproduction":{"status":"not_run","reason":"No sandbox telemetry or source repository is connected yet."},
      "proposed_resolution":"Do not change production. Reconcile a small sample against the source of truth, then create a tested patch in an isolated branch if a code defect is confirmed.",
      "validation":["Add a regression test for the confirmed mismatch","Run relevant unit/integration tests","Compare before/after output against agreed sample"],
      "outcome":"awaiting_evidence","human_review_required":True}
    with store.connect() as db:
        db.execute("UPDATE requests SET investigation=?,status='investigating',updated_at=? WHERE id=?",
          (_json(investigation),store.now(),rid))
        store.event(db,rid,"agent","bug_investigation_started",{"trigger":trigger,"evidence_count":len(evidence)})

async def build_prd(rid):
    item = store.get_request(rid)
    if not item: return
    prd = {"problem_statement":item["description"],"users_and_needs":"To be confirmed with stakeholders",
      "business_outcome":"Define a measurable baseline before selecting a solution",
      "proposed_solution":"Explore alternatives only after understanding the workflow and root need",
      "alternatives":["Process or configuration change","Improve an existing capability","Build a new capability"],
      "scope":{"in_scope":[],"out_of_scope":["Unvalidated assumptions"]},
      "acceptance_criteria":["Given the agreed user and workflow, when the capability is used, then the intended task can be completed"],
      "success_metrics":[{"metric":"Task completion rate","target":"Set baseline and target with stakeholder"},
                         {"metric":"Time to complete task","target":"Set baseline and target with stakeholder"}],
      "edge_cases":["Permissions and role differences","Partial failures and retries","Conflicting or stale data"],
      "dependencies":["Existing system capability and data availability must be checked"],
      "open_questions":item["context"]["classification"].get("missing_questions",[]),
      "approval":{"state":"pending","required_from":"product stakeholder"}}
    with store.connect() as db:
        db.execute("UPDATE requests SET prd=?,status='awaiting_approval',updated_at=? WHERE id=?",
          (_json(prd),store.now(),rid))
        store.event(db,rid,"agent","prd_generated",{"open_questions":prd["open_questions"]})

def approve(rid, actor, decision, note=""):
    item=store.get_request(rid)
    if not item:return None
    context=item["context"]; context["approvals"].append({"actor":actor,"decision":decision,"note":note,"at":store.now()})
    status="approved" if decision=="approve" else "needs_information"
    with store.connect() as db:
        db.execute("UPDATE requests SET status=?,context=?,updated_at=? WHERE id=?",(status,_json(context),store.now(),rid))
        store.event(db,rid,actor,"approval_"+decision,{"note":note})
        if decision=="approve":
            store.event(db,rid,"agent","engineering_work_ready",{"message":"Approval recorded; create actionable engineering tasks after scope confirmation."})
    return store.get_request(rid)

def update_status(rid, actor, status, note=""):
    allowed={"triage","investigating","blocked","in_progress","resolved","reopened","needs_information"}
    if status not in allowed: raise ValueError("Unsupported status")
    item=store.get_request(rid)
    if not item:return None
    with store.connect() as db:
        db.execute("UPDATE requests SET status=?,updated_at=? WHERE id=?",(status,store.now(),rid))
        store.event(db,rid,actor,"status_changed",{"from":item["status"],"to":status,"note":note})
    return store.get_request(rid)


def record_test_result(rid, actor, passed, summary, details=""):
    """Failed tests block closure and create an auditable escalation record."""
    item = store.get_request(rid)
    if not item:
        return None
    investigation = item.get("investigation") or {}
    runs = investigation.setdefault("test_runs", [])
    run = {"passed": passed, "summary": summary, "details": details, "at": store.now()}
    runs.append(run)
    if passed:
        investigation["outcome"] = "validation_passed_pending_human_review"
        investigation["human_review_required"] = True
        status, action = "awaiting_approval", "tests_passed_human_review_required"
    else:
        investigation["outcome"] = "failed_escalated"
        investigation["human_review_required"] = True
        investigation["recovery"] = [
            "Preserve failing test output and proposed patch without applying it.",
            "Revisit expected/actual behavior and assumptions with the requester.",
            "Reproduce the failure in an isolated sandbox and inspect dependencies.",
            "Escalate the evidence bundle to an engineer; do not mark resolved."
        ]
        status, action = "blocked", "tests_failed_escalated"
    with store.connect() as db:
        db.execute("UPDATE requests SET investigation=?,status=?,updated_at=? WHERE id=?",
                   (_json(investigation), status, store.now(), rid))
        store.event(db, rid, actor, action, run)
    return store.get_request(rid)
