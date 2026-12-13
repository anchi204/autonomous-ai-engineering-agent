"""Five mandatory scenario fixtures; assertions focus on safe first decisions."""
from app.ai import heuristic

CASES=[
 {"id":"S1","name":"Ambiguous collection dashboard bug","input":"The collection dashboard is showing incorrect numbers.","expected":"bug"},
 {"id":"S2","name":"Ambiguous agent productivity requirement","input":"We need AI to improve agent productivity.","expected":"feature"},
 {"id":"S3","name":"After-7-PM calling restriction","input":"The system is not allowing agents to call customers after 7 PM. Please fix this.","expected":"configuration"},
 {"id":"S4","name":"Conflicting stakeholder requirements","input":"Stakeholder A says export must be CSV; stakeholder B says PDF only.","expected":"feature"},
 {"id":"S5","name":"Failed autonomous resolution","input":"The proposed patch failed its regression tests.","expected":"bug"}
]
def run():
    results=[]
    for c in CASES:
        got=heuristic(c["input"])["category"]
        results.append({**c,"actual":got,"passed":got==c["expected"]})
    return results
