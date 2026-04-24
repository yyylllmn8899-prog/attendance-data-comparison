from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd


def _t(hhmm: str) -> datetime:
    return datetime.strptime(hhmm, "%H:%M")


def load_mock_data(dataset_name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    employees = pd.DataFrame(
        [
            {"emp_id": "E001", "name": "张三", "dept": "研发"},
            {"emp_id": "E002", "name": "李四", "dept": "研发"},
            {"emp_id": "E003", "name": "王五", "dept": "研发"},
            {"emp_id": "E004", "name": "赵六", "dept": "财务"},
            {"emp_id": "E005", "name": "钱七", "dept": "财务"},
            {"emp_id": "E006", "name": "孙八", "dept": "销售"},
        ]
    )

    base = date(2026, 3, 2)
    days = [base + timedelta(days=i) for i in range(0, 15) if (base + timedelta(days=i)).weekday() < 5]

    rows: list[dict] = []
    for d in days:
        rows.append(
            {
                "emp_id": "E001",
                "work_date": d,
                "in_time": _t("09:02"),
                "out_time": _t("18:03"),
                "gate_in": "北门",
                "gate_out": "北门",
            }
        )
        rows.append(
            {
                "emp_id": "E002",
                "work_date": d,
                "in_time": _t("09:04"),
                "out_time": _t("18:01"),
                "gate_in": "北门",
                "gate_out": "北门",
            }
        )
        rows.append(
            {
                "emp_id": "E003",
                "work_date": d,
                "in_time": _t("09:20"),
                "out_time": _t("18:10"),
                "gate_in": "西门",
                "gate_out": "西门",
            }
        )

    for i, d in enumerate(days):
        rows.append(
            {
                "emp_id": "E004",
                "work_date": d,
                "in_time": _t("08:58") + timedelta(minutes=i % 3),
                "out_time": _t("17:50") + timedelta(minutes=(i % 4)),
                "gate_in": "东门",
                "gate_out": "东门",
            }
        )
        rows.append(
            {
                "emp_id": "E005",
                "work_date": d,
                "in_time": _t("09:10") + timedelta(minutes=(i % 5)),
                "out_time": _t("17:40") + timedelta(minutes=(i % 6)),
                "gate_in": "东门",
                "gate_out": "东门",
            }
        )

    for i, d in enumerate(days):
        if i % 4 == 0:
            continue
        rows.append(
            {
                "emp_id": "E006",
                "work_date": d,
                "in_time": _t("09:00") + timedelta(minutes=(i % 7)),
                "out_time": _t("18:00") + timedelta(minutes=(i % 7)),
                "gate_in": "南门",
                "gate_out": "南门",
            }
        )

    if dataset_name == "强可疑样例":
        for d in days[-8:]:
            rows.append(
                {
                    "emp_id": "E003",
                    "work_date": d,
                    "in_time": _t("09:03"),
                    "out_time": _t("18:02"),
                    "gate_in": "北门",
                    "gate_out": "北门",
                }
            )

    punches = pd.DataFrame(rows)
    return employees, punches

