import pytest
from app.ai import heuristic

@pytest.mark.parametrize("text,expected",[
 ("The collection dashboard is showing incorrect numbers.","bug"),
 ("We need AI to improve agent productivity.","feature"),
 ("The system is not allowing agents to call customers after 7 PM. Please fix this.","configuration"),
 ("The proposed bug fix failed its regression tests.","bug"),
])
def test_initial_classification(text,expected):
    assert heuristic(text)["category"] == expected

def test_bug_asks_for_evidence():
    result=heuristic("The collection dashboard is showing incorrect numbers.")
    assert result["missing_questions"]
    assert any("expected" in q.lower() for q in result["missing_questions"])

def test_feature_asks_for_outcome():
    result=heuristic("We need AI to improve agent productivity.")
    assert any("outcome" in q.lower() for q in result["missing_questions"])
