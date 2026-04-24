from __future__ import annotations


def build_compact_json(*, result: dict, sample_size: int = 50) -> dict:
    summary = result["summary"].copy()
    pairs = result["suspicious_pairs"]

    def pair_compact(p: dict) -> dict:
        daily = p["daily"]
        similar_dates = [r["日期"] for r in daily if r["相似"] == "是"]
        sample_dates = similar_dates[:10]
        return {
            "dept": p["dept"],
            "a": {"emp_id": p["a"]["emp_id"], "name": p["a"]["name"]},
            "b": {"emp_id": p["b"]["emp_id"], "name": p["b"]["name"]},
            "shared_days": p["shared_days"],
            "similar_days": p["similar_days"],
            "similarity": round(float(p["similarity"]), 4),
            "risk_level": p["risk_level"],
            "typical_behavior": p["typical_behavior"],
            "sample_similar_dates": sample_dates,
        }

    top_pairs = [pair_compact(p) for p in pairs[: max(0, int(sample_size))]]
    return {
        "version": "mvp-mock-v1",
        "summary": {
            "total_employees": summary["total_employees"],
            "total_pairs_compared": summary["total_pairs_compared"],
            "pairs_with_enough_shared_days": summary["pairs_with_enough_shared_days"],
            "suspicious_pairs_count": summary["suspicious_pairs_count"],
        },
        "config": summary["config"],
        "suspicious_pairs_top": top_pairs,
        "ai_notes_placeholder": {
            "risk_level_rule": "基于相似度与共同工作日的简单分级（占位）",
            "suggested_checks": [
                "抽查样本日期的门禁录像与访客登记",
                "核对门禁设备时间同步与出入口归属",
                "核对排班与外勤/出差记录",
            ],
        },
    }


def build_compact_json_for_view(*, result: dict, pairs_view: list[dict], sample_size: int = 50) -> dict:
    cloned = {
        "summary": result["summary"],
        "suspicious_pairs": pairs_view,
    }
    return build_compact_json(result=cloned, sample_size=sample_size)
