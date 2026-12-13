"""LLM adapter with strict JSON parsing and deterministic fallback."""
import json, re
import httpx
from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

SYSTEM = """You are an experienced product+engineering triage agent. Be evidence-led and do not invent facts.
Classify each request as exactly one of: bug, feature, enhancement, configuration, duplicate.
Ask only the most valuable missing question(s), never repeat answered questions. Distinguish expected from actual behaviour.
For bugs, propose safe investigation steps; never claim to have inspected real logs or production systems.
For product requests, challenge the proposed solution and identify user/business outcome.
Return ONLY valid JSON with keys: title, category, confidence (0..1), summary, missing_questions (array),
assumptions (array), next_action, rationale, affected_users (array), impact, expected_behavior, actual_behavior.
Use category=configuration when a rule may be intentional (e.g. time/compliance restriction) until evidence resolves it.
"""

def heuristic(text, prior=""):
    t = (prior + " " + text).lower()
    if any(w in t for w in ("after 7 pm","after 7pm","compliance","dialing window","configuration")):
        category, confidence = "configuration", .68
    elif any(w in t for w in ("wrong","incorrect","not working","broken","error","fails","slow","not receiving")):
        category, confidence = "bug", .76
    elif any(w in t for w in ("improve","need an option","add ","would like","we need","new feature")):
        category, confidence = "feature", .64
    else:
        category, confidence = "feature", .45
    questions = []
    if category == "bug":
        questions = ["What result did you expect, and what result are you seeing?"]
        if not any(x in t for x in ("when","since","started","yesterday","today")):
            questions.append("When did this start, and is it affecting everyone or only some users?")
        if "collection" in t or "number" in t:
            questions.append("Which date range, metric, and source should the dashboard numbers be compared against?")
    elif category in ("feature","enhancement"):
        questions = ["Which users are affected, and what task are they trying to complete?"]
        questions.append("What measurable outcome would show that this change worked?")
    else:
        questions = ["Is this restriction documented or configured by an administrator, and which policy should apply?"]
    return {"title": text.strip()[:90], "category": category, "confidence": confidence,
            "summary": text.strip(), "missing_questions": questions[:2],
            "assumptions": ["No connected production telemetry or policy source has been queried."],
            "next_action": "gather_context" if questions else "investigate",
            "rationale": "Initial keyword and context assessment; revisit classification when evidence arrives.",
            "affected_users": [], "impact": "Not yet quantified", "expected_behavior": "", "actual_behavior": ""}

async def reason(text, prior=""):
    if not LLM_API_KEY:
        return heuristic(text, prior)
    payload = {"model": LLM_MODEL, "temperature": 0.1, "response_format": {"type":"json_object"},
               "messages":[{"role":"system","content":SYSTEM},
                           {"role":"user","content":json.dumps({"request":text,"prior_context":prior})}]}
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.post(LLM_BASE_URL + "/chat/completions",
                headers={"Authorization":"Bearer "+LLM_API_KEY}, json=payload)
            r.raise_for_status()
            data = r.json()
            parsed = json.loads(data["choices"][0]["message"]["content"])
            allowed = {"bug","feature","enhancement","configuration","duplicate"}
            if parsed.get("category") not in allowed: raise ValueError("invalid category")
            parsed["confidence"] = max(0,min(1,float(parsed.get("confidence",.5))))
            parsed["missing_questions"] = list(parsed.get("missing_questions", []))[:3]
            parsed["assumptions"] = list(parsed.get("assumptions", []))
            return parsed
    except Exception:
        result = heuristic(text, prior)
        result["rationale"] += " Model unavailable or returned invalid output; safe fallback used."
        return result
