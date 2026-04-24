from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

import pandas as pd

from attendance_tool.scoring import compute_risk_level, build_typical_behavior
from attendance_tool.time_utils import minutes_diff


@dataclass(frozen=True)
class Employee:
    emp_id: str
    name: str
    dept: str


def analyze_suspicious_pairs(
    *,
    employees: pd.DataFrame | None,
    punches: pd.DataFrame,
    time_threshold_minutes: int,
    similarity_threshold: float,
    min_shared_days: int,
) -> dict:
    if employees is None:
        emp_ids = sorted({str(x) for x in punches.get("emp_id", pd.Series(dtype=str)).dropna().tolist()})
        employees = pd.DataFrame(
            [{"emp_id": emp_id, "name": emp_id, "dept": "全部"} for emp_id in emp_ids]
        )

    emps = [Employee(**r) for r in employees.to_dict(orient="records")]
    emp_by_id = {e.emp_id: e for e in emps}

    required_cols = {"emp_id", "work_date", "in_time", "out_time", "gate_in", "gate_out"}
    missing = required_cols - set(punches.columns)
    if missing:
        raise ValueError(f"punches 缺少字段: {sorted(missing)}")

    p = punches.copy()
    p["work_date"] = pd.to_datetime(p["work_date"]).dt.date
    p = p.sort_values(["emp_id", "work_date"])
    daily_by_emp: dict[str, dict[date, dict]] = {}
    for r in p.to_dict(orient="records"):
        emp_id = str(r["emp_id"])
        if emp_id not in emp_by_id:
            continue
        d = r["work_date"]
        daily_by_emp.setdefault(emp_id, {})[d] = r

    emps_by_dept: dict[str, list[Employee]] = {}
    for e in emps:
        emps_by_dept.setdefault(e.dept, []).append(e)

    total_pairs_compared = 0
    pairs_with_enough_shared_days = 0
    suspicious_pairs: list[dict] = []

    for dept, dept_emps in emps_by_dept.items():
        dept_emps = sorted(dept_emps, key=lambda x: x.emp_id)
        for i in range(0, len(dept_emps)):
            for j in range(i + 1, len(dept_emps)):
                a = dept_emps[i]
                b = dept_emps[j]
                total_pairs_compared += 1

                a_days = set(daily_by_emp.get(a.emp_id, {}).keys())
                b_days = set(daily_by_emp.get(b.emp_id, {}).keys())
                shared = sorted(a_days & b_days)
                if len(shared) < min_shared_days:
                    continue

                pairs_with_enough_shared_days += 1
                daily_rows = []
                similar_days = 0
                for d in shared:
                    ra = daily_by_emp[a.emp_id][d]
                    rb = daily_by_emp[b.emp_id][d]

                    in_min = minutes_diff(ra["in_time"], rb["in_time"])
                    out_min = minutes_diff(ra["out_time"], rb["out_time"])
                    gate_in_same = str(ra["gate_in"]) == str(rb["gate_in"])
                    gate_out_same = str(ra["gate_out"]) == str(rb["gate_out"])
                    is_similar = (
                        in_min <= time_threshold_minutes
                        and out_min <= time_threshold_minutes
                        and gate_in_same
                        and gate_out_same
                    )
                    if is_similar:
                        similar_days += 1

                    daily_rows.append(
                        {
                            "日期": d.isoformat(),
                            "A上班": _fmt_time(ra["in_time"]),
                            "B上班": _fmt_time(rb["in_time"]),
                            "上班差(分)": in_min,
                            "A下班": _fmt_time(ra["out_time"]),
                            "B下班": _fmt_time(rb["out_time"]),
                            "下班差(分)": out_min,
                            "A入口": ra["gate_in"],
                            "B入口": rb["gate_in"],
                            "A出口": ra["gate_out"],
                            "B出口": rb["gate_out"],
                            "相似": "是" if is_similar else "否",
                        }
                    )

                similarity = (similar_days / len(shared)) if len(shared) else 0.0
                if similarity < similarity_threshold:
                    continue

                risk_level = compute_risk_level(similarity=similarity, shared_days=len(shared))
                typical_behavior = build_typical_behavior(
                    daily=daily_rows,
                    similarity=similarity,
                    shared_days=len(shared),
                    time_threshold_minutes=time_threshold_minutes,
                )

                suspicious_pairs.append(
                    {
                        "dept": dept,
                        "a": asdict(a),
                        "b": asdict(b),
                        "shared_days": len(shared),
                        "similar_days": similar_days,
                        "similarity": float(similarity),
                        "risk_level": risk_level,
                        "typical_behavior": typical_behavior,
                        "daily": daily_rows,
                    }
                )

    suspicious_pairs = sorted(
        suspicious_pairs,
        key=lambda x: (x["similarity"], x["shared_days"]),
        reverse=True,
    )

    summary = {
        "total_employees": len(emps),
        "total_pairs_compared": total_pairs_compared,
        "pairs_with_enough_shared_days": pairs_with_enough_shared_days,
        "suspicious_pairs_count": len(suspicious_pairs),
        "config": {
            "time_threshold_minutes": time_threshold_minutes,
            "similarity_threshold": similarity_threshold,
            "min_shared_days": min_shared_days,
        },
    }

    return {
        "summary": summary,
        "suspicious_pairs": suspicious_pairs,
    }


def _fmt_time(value) -> str:
    ts = pd.to_datetime(value)
    return ts.strftime("%H:%M")
