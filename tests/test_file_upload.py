import pandas as pd

from attendance_tool.file_upload import (
    build_employee_mapping,
    build_punches_daily_mapping,
    build_punches_event_mapping,
    clean_employees,
    clean_punches_daily,
    clean_punches_event,
    read_and_concat_tables,
)


def test_clean_employees_and_daily_punches() -> None:
    employees_raw = pd.DataFrame(
        [
            {"工号": "001", "姓名": "张三", "部门": "研发"},
            {"工号": "002", "姓名": "李四", "部门": "研发"},
        ]
    )
    emp_map = build_employee_mapping(employees_raw)
    employees = clean_employees(employees_raw, emp_map)
    assert set(employees.columns) == {"emp_id", "name", "dept"}
    assert employees.loc[0, "emp_id"] == "001"
    assert employees.loc[0, "dept"] == "研发"

    punches_raw = pd.DataFrame(
        [
            {"工号": "001", "日期": "2026-03-03", "上班时间": "09:05", "下班时间": "18:01", "出入口": "北门"},
            {"工号": "001", "日期": "2026-03-03", "上班时间": "09:02", "下班时间": "18:10", "出入口": "北门"},
            {"工号": "002", "日期": "2026-03-03", "上班时间": "09:04", "下班时间": "18:03", "出入口": "北门"},
        ]
    )
    p_map = build_punches_daily_mapping(punches_raw)
    punches = clean_punches_daily(punches_raw, p_map)
    assert set(punches.columns) == {"emp_id", "work_date", "in_time", "out_time", "gate_in", "gate_out"}
    assert len(punches[punches["emp_id"].eq("001")]) == 1
    row = punches[punches["emp_id"].eq("001")].iloc[0]
    assert str(row["gate_in"]) == "北门"
    assert str(row["gate_out"]) == "北门"
    assert pd.to_datetime(row["in_time"]).strftime("%H:%M") == "09:02"
    assert pd.to_datetime(row["out_time"]).strftime("%H:%M") == "18:10"


def test_clean_event_punches() -> None:
    punches_raw = pd.DataFrame(
        [
            {"工号": "001", "刷卡时间": "2026-03-03 09:01:00", "方向": "进", "出入口": "北门"},
            {"工号": "001", "刷卡时间": "2026-03-03 18:02:00", "方向": "出", "出入口": "北门"},
            {"工号": "002", "刷卡时间": "2026-03-03 09:03:00", "方向": "in", "出入口": "北门"},
            {"工号": "002", "刷卡时间": "2026-03-03 18:05:00", "方向": "out", "出入口": "北门"},
        ]
    )
    p_map = build_punches_event_mapping(punches_raw)
    punches = clean_punches_event(punches_raw, p_map)
    assert len(punches) == 2
    r1 = punches[punches["emp_id"].eq("001")].iloc[0]
    assert pd.to_datetime(r1["in_time"]).strftime("%H:%M") == "09:01"
    assert pd.to_datetime(r1["out_time"]).strftime("%H:%M") == "18:02"
    assert str(r1["gate_in"]) == "北门"
    assert str(r1["gate_out"]) == "北门"


def test_clean_event_punches_without_direction() -> None:
    punches_raw = pd.DataFrame(
        [
            {"工号": "001", "刷卡时间": "2026-03-03 09:01:00", "出入口": "北门"},
            {"工号": "001", "刷卡时间": "2026-03-03 18:02:00", "出入口": "北门"},
            {"工号": "001", "刷卡时间": "2026-03-03 12:00:00", "出入口": "北门"},
        ]
    )
    p_map = build_punches_event_mapping(punches_raw)
    punches = clean_punches_event(punches_raw, p_map)
    r1 = punches[punches["emp_id"].eq("001")].iloc[0]
    assert pd.to_datetime(r1["in_time"]).strftime("%H:%M") == "09:01"
    assert pd.to_datetime(r1["out_time"]).strftime("%H:%M") == "18:02"


def test_read_and_concat_tables_csv() -> None:
    a = "工号,姓名,部门\n001,张三,研发\n"
    b = "工号,姓名,部门\n002,李四,研发\n"
    df = read_and_concat_tables(
        [
            {"name": "a.csv", "bytes": a.encode("utf-8")},
            {"name": "b.csv", "bytes": b.encode("utf-8")},
        ]
    )
    assert len(df) == 2
