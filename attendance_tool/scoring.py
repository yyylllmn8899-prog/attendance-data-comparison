from __future__ import annotations

from collections import Counter
from datetime import date


def compute_risk_level(*, similarity: float, shared_days: int) -> str:
    if shared_days >= 10 and similarity >= 0.85:
        return "高"
    if shared_days >= 7 and similarity >= 0.75:
        return "中"
    return "低"


def build_typical_behavior(
    *,
    daily: list[dict],
    similarity: float,
    shared_days: int,
    time_threshold_minutes: int,
) -> str:
    similar_dates = [d["日期"] for d in daily if d["相似"] == "是"]
    streak = _longest_streak(similar_dates)
    gates_in = Counter([d["A入口"] for d in daily if d["相似"] == "是"])
    most_gate, gate_cnt = ("-", 0)
    if gates_in:
        most_gate, gate_cnt = gates_in.most_common(1)[0]
    return (
        f"共同工作日 {shared_days} 天，其中高度相似 {len(similar_dates)} 天（{similarity * 100:.0f}%）；"
        f"最长连续相似 {streak} 天；"
        f"主要出入口 {most_gate}（{gate_cnt} 天）；"
        f"时间差阈值 {time_threshold_minutes} 分钟。"
    )


def _longest_streak(dates_iso: list[str]) -> int:
    if not dates_iso:
        return 0
    ds = sorted([date.fromisoformat(x) for x in dates_iso])
    best = 1
    cur = 1
    for i in range(1, len(ds)):
        if (ds[i] - ds[i - 1]).days == 1:
            cur += 1
            best = max(best, cur)
        else:
            cur = 1
    return best

