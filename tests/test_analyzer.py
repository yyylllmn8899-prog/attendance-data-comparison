import pandas as pd

from attendance_tool.analyzer import analyze_suspicious_pairs
from attendance_tool.mock_data import load_mock_data


def test_analyze_returns_summary_and_pairs() -> None:
    employees, punches = load_mock_data("强可疑样例")
    result = analyze_suspicious_pairs(
        employees=employees,
        punches=punches,
        time_threshold_minutes=5,
        similarity_threshold=0.7,
        min_shared_days=5,
    )
    assert "summary" in result
    assert "suspicious_pairs" in result
    assert result["summary"]["total_employees"] == 6
    assert result["summary"]["total_pairs_compared"] > 0


def test_similarity_calculation_bounds() -> None:
    employees, punches = load_mock_data("基础样例")
    result = analyze_suspicious_pairs(
        employees=employees,
        punches=punches,
        time_threshold_minutes=5,
        similarity_threshold=0.0,
        min_shared_days=5,
    )
    assert len(result["suspicious_pairs"]) >= 1
    for p in result["suspicious_pairs"]:
        assert 0.0 <= float(p["similarity"]) <= 1.0
        assert p["shared_days"] >= 5
        assert p["similar_days"] <= p["shared_days"]


def test_analyze_without_employees_table() -> None:
    _, punches = load_mock_data("强可疑样例")
    result = analyze_suspicious_pairs(
        employees=None,
        punches=punches,
        time_threshold_minutes=5,
        similarity_threshold=0.7,
        min_shared_days=5,
    )
    assert result["summary"]["total_employees"] >= 1
