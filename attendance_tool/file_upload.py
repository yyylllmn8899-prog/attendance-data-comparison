from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Any, Iterable

import pandas as pd


@dataclass(frozen=True)
class EmployeeMapping:
    emp_id_col: str
    name_col: str | None
    dept_col: str


@dataclass(frozen=True)
class PunchesDailyMapping:
    emp_id_col: str
    work_date_col: str
    in_time_col: str
    out_time_col: str
    gate_in_col: str | None
    gate_out_col: str | None
    gate_col: str | None


@dataclass(frozen=True)
class PunchesEventMapping:
    emp_id_col: str
    work_date_col: str | None
    time_col: str | None
    datetime_col: str | None
    direction_col: str | None
    gate_col: str | None


def read_table(uploaded_file) -> pd.DataFrame:
    name = getattr(uploaded_file, "name", "")
    data = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()
    return read_table_bytes(name=str(name), data=data)


def read_table_bytes(*, name: str, data: bytes) -> pd.DataFrame:
    lower = str(name).lower()
    if lower.endswith((".xlsx", ".xls")):
        return pd.read_excel(BytesIO(data))
    if lower.endswith(".csv"):
        return _read_csv_with_fallbacks(data)
    raise ValueError("仅支持 xlsx/xls/csv 文件")


def read_and_concat_tables(files: list[dict[str, Any]]) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for f in files:
        frames.append(read_table_bytes(name=str(f["name"]), data=f["bytes"]))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def auto_pick_column(df: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    norm_map = {_norm_col(c): c for c in df.columns}
    for cand in candidates:
        key = _norm_col(cand)
        if key in norm_map:
            return norm_map[key]
    return None


def build_employee_mapping(df: pd.DataFrame) -> EmployeeMapping:
    emp_id = auto_pick_column(df, ["emp_id", "employee_id", "工号", "员工工号", "人员工号", "员工编号", "人员编号", "编号", "id"])
    dept = auto_pick_column(df, ["dept", "department", "部门", "部门名称", "组织", "组织名称", "科室", "事业部"])
    name = auto_pick_column(df, ["name", "姓名", "员工姓名", "人员姓名"])
    if not emp_id or not dept:
        raise ValueError(
            "员工信息表需要至少包含工号与部门列。已检测列: " + ", ".join([str(c) for c in df.columns])
        )
    return EmployeeMapping(emp_id_col=emp_id, name_col=name, dept_col=dept)


def detect_punches_mode(df: pd.DataFrame) -> str:
    has_in = auto_pick_column(df, ["in_time", "上班", "上班时间", "签到时间", "上班打卡时间"]) is not None
    has_out = auto_pick_column(df, ["out_time", "下班", "下班时间", "签退时间", "下班打卡时间"]) is not None
    has_dt = auto_pick_column(df, ["datetime", "打卡时间", "刷卡时间", "时间", "timestamp", "check_time"]) is not None

    if has_in and has_out:
        return "daily"
    if has_dt:
        return "event"
    return "daily"


def build_punches_daily_mapping(df: pd.DataFrame) -> PunchesDailyMapping:
    emp_id = auto_pick_column(df, ["emp_id", "employee_id", "工号", "员工工号", "人员工号", "员工编号", "人员编号"])
    work_date = auto_pick_column(df, ["work_date", "date", "日期", "打卡日期", "考勤日期", "工作日期"])
    in_time = auto_pick_column(df, ["in_time", "上班", "上班时间", "签到时间", "上班打卡时间"]) 
    out_time = auto_pick_column(df, ["out_time", "下班", "下班时间", "签退时间", "下班打卡时间"]) 

    gate_in = auto_pick_column(df, ["gate_in", "入口", "进门", "入口名称", "进门口", "进门出入口", "进入出入口"])
    gate_out = auto_pick_column(df, ["gate_out", "出口", "出门", "出口名称", "出门口", "出门出入口", "离开出入口"])
    gate = auto_pick_column(df, ["gate", "出入口", "门禁点", "通道", "位置", "出入口名称", "门"])

    if not emp_id or not work_date or not in_time or not out_time:
        raise ValueError(
            "打卡记录表（每日汇总）需要至少包含工号、日期、上班时间、下班时间列。已检测列: "
            + ", ".join([str(c) for c in df.columns])
        )
    return PunchesDailyMapping(
        emp_id_col=emp_id,
        work_date_col=work_date,
        in_time_col=in_time,
        out_time_col=out_time,
        gate_in_col=gate_in,
        gate_out_col=gate_out,
        gate_col=gate,
    )


def build_punches_event_mapping(df: pd.DataFrame) -> PunchesEventMapping:
    emp_id = auto_pick_column(df, ["emp_id", "employee_id", "工号", "员工工号", "人员工号", "员工编号", "人员编号"])
    work_date = auto_pick_column(df, ["work_date", "date", "日期", "打卡日期", "考勤日期", "工作日期"])
    dt = auto_pick_column(df, ["datetime", "打卡时间", "刷卡时间", "时间", "timestamp", "check_time"]) 
    t = auto_pick_column(df, ["time", "时刻", "打卡时刻", "时间(时分)", "打卡时间(时分)"]) 
    direction = auto_pick_column(df, ["direction", "进出", "进出方向", "方向", "出入", "出入方向", "in_out", "type"]) 
    gate = auto_pick_column(df, ["gate", "出入口", "门禁点", "通道", "位置", "出入口名称", "门"]) 

    if not emp_id or (not dt and not (work_date and t)):
        raise ValueError(
            "打卡记录表（打卡明细）需要至少包含工号、打卡时间（或 日期+时刻）列。已检测列: "
            + ", ".join([str(c) for c in df.columns])
        )
    return PunchesEventMapping(
        emp_id_col=emp_id,
        work_date_col=work_date,
        time_col=t,
        datetime_col=dt,
        direction_col=direction,
        gate_col=gate,
    )


def clean_employees(df: pd.DataFrame, mapping: EmployeeMapping) -> pd.DataFrame:
    cols = [mapping.emp_id_col, mapping.dept_col]
    if mapping.name_col:
        cols.append(mapping.name_col)
    raw = df[cols].copy()
    ren = {mapping.emp_id_col: "emp_id", mapping.dept_col: "dept"}
    if mapping.name_col:
        ren[mapping.name_col] = "name"
    raw = raw.rename(columns=ren)
    raw["emp_id"] = raw["emp_id"].apply(_coerce_id)
    raw["dept"] = raw["dept"].astype(str).str.strip().replace({"nan": ""})
    if "name" not in raw.columns:
        raw["name"] = raw["emp_id"]
    else:
        raw["name"] = raw["name"].astype(str).str.strip().replace({"nan": ""})
        raw.loc[raw["name"].eq(""), "name"] = raw.loc[raw["name"].eq(""), "emp_id"]

    raw = raw[raw["emp_id"].ne("")]
    raw.loc[raw["dept"].eq(""), "dept"] = "未知"
    raw = raw.drop_duplicates(subset=["emp_id"], keep="first")
    return raw[["emp_id", "name", "dept"]].reset_index(drop=True)


def clean_punches_daily(df: pd.DataFrame, mapping: PunchesDailyMapping) -> pd.DataFrame:
    keep = [
        mapping.emp_id_col,
        mapping.work_date_col,
        mapping.in_time_col,
        mapping.out_time_col,
    ]
    for c in [mapping.gate_in_col, mapping.gate_out_col, mapping.gate_col]:
        if c:
            keep.append(c)

    raw = df[keep].copy()
    ren = {
        mapping.emp_id_col: "emp_id",
        mapping.work_date_col: "work_date",
        mapping.in_time_col: "in_time",
        mapping.out_time_col: "out_time",
    }
    if mapping.gate_in_col:
        ren[mapping.gate_in_col] = "gate_in"
    if mapping.gate_out_col:
        ren[mapping.gate_out_col] = "gate_out"
    if mapping.gate_col:
        ren[mapping.gate_col] = "gate"
    raw = raw.rename(columns=ren)
    raw["emp_id"] = raw["emp_id"].apply(_coerce_id)
    raw["work_date"] = pd.to_datetime(raw["work_date"], errors="coerce").dt.date
    raw["in_time_ts"] = pd.to_datetime(raw["in_time"], errors="coerce")
    raw["out_time_ts"] = pd.to_datetime(raw["out_time"], errors="coerce")

    if "gate_in" not in raw.columns and "gate" in raw.columns:
        raw["gate_in"] = raw["gate"]
    if "gate_out" not in raw.columns and "gate" in raw.columns:
        raw["gate_out"] = raw["gate"]
    if "gate_in" not in raw.columns:
        raw["gate_in"] = "未知"
    if "gate_out" not in raw.columns:
        raw["gate_out"] = "未知"

    raw["gate_in"] = raw["gate_in"].astype(str).str.strip().replace({"nan": ""})
    raw["gate_out"] = raw["gate_out"].astype(str).str.strip().replace({"nan": ""})
    raw.loc[raw["gate_in"].eq(""), "gate_in"] = "未知"
    raw.loc[raw["gate_out"].eq(""), "gate_out"] = "未知"

    raw = raw[raw["emp_id"].ne("")]
    raw = raw.dropna(subset=["work_date", "in_time_ts", "out_time_ts"])

    first_in = (
        raw.sort_values(["emp_id", "work_date", "in_time_ts"])
        .groupby(["emp_id", "work_date"], as_index=False)
        .first()
    )
    last_out = (
        raw.sort_values(["emp_id", "work_date", "out_time_ts"])
        .groupby(["emp_id", "work_date"], as_index=False)
        .last()
    )

    merged = first_in[["emp_id", "work_date", "in_time_ts", "gate_in"]].merge(
        last_out[["emp_id", "work_date", "out_time_ts", "gate_out"]],
        on=["emp_id", "work_date"],
        how="inner",
    )
    merged = merged.rename(columns={"in_time_ts": "in_time", "out_time_ts": "out_time"})
    return merged[["emp_id", "work_date", "in_time", "out_time", "gate_in", "gate_out"]].reset_index(
        drop=True
    )


def clean_punches_event(df: pd.DataFrame, mapping: PunchesEventMapping) -> pd.DataFrame:
    keep: list[str] = [mapping.emp_id_col]
    if mapping.direction_col:
        keep.append(mapping.direction_col)
    if mapping.datetime_col:
        keep.append(mapping.datetime_col)
    if mapping.work_date_col:
        keep.append(mapping.work_date_col)
    if mapping.time_col:
        keep.append(mapping.time_col)
    if mapping.gate_col:
        keep.append(mapping.gate_col)

    raw = df[keep].copy()
    ren: dict[str, str] = {mapping.emp_id_col: "emp_id"}
    if mapping.direction_col:
        ren[mapping.direction_col] = "direction"
    if mapping.datetime_col:
        ren[mapping.datetime_col] = "datetime"
    if mapping.work_date_col:
        ren[mapping.work_date_col] = "work_date"
    if mapping.time_col:
        ren[mapping.time_col] = "time"
    if mapping.gate_col:
        ren[mapping.gate_col] = "gate"
    raw = raw.rename(columns=ren)
    raw["emp_id"] = raw["emp_id"].apply(_coerce_id)

    if "datetime" in raw.columns:
        raw["event_ts"] = pd.to_datetime(raw["datetime"], errors="coerce")
    else:
        raw["event_ts"] = pd.to_datetime(
            raw["work_date"].astype(str) + " " + raw["time"].astype(str),
            errors="coerce",
        )

    raw["work_date"] = raw["event_ts"].dt.date
    if "direction" not in raw.columns:
        raw["direction"] = ""
    raw["direction_norm"] = raw["direction"].astype(str).str.strip().str.lower()
    raw["is_in"] = raw["direction_norm"].apply(_is_in)
    raw["is_out"] = raw["direction_norm"].apply(_is_out)
    if mapping.direction_col is None:
        raw["is_in"] = True
        raw["is_out"] = True
    if "gate" not in raw.columns:
        raw["gate"] = "未知"
    raw["gate"] = raw["gate"].astype(str).str.strip().replace({"nan": ""})
    raw.loc[raw["gate"].eq(""), "gate"] = "未知"

    raw = raw[raw["emp_id"].ne("")]
    raw = raw.dropna(subset=["event_ts", "work_date"])

    def agg(g: pd.DataFrame) -> dict[str, Any]:
        in_g = g[g["is_in"]]
        out_g = g[g["is_out"]]

        base_in = in_g if len(in_g) else g
        base_out = out_g if len(out_g) else g

        in_idx = base_in["event_ts"].idxmin()
        out_idx = base_out["event_ts"].idxmax()

        in_ts = g.loc[in_idx, "event_ts"]
        out_ts = g.loc[out_idx, "event_ts"]
        gate_in = g.loc[in_idx, "gate"]
        gate_out = g.loc[out_idx, "gate"]

        return {
            "emp_id": str(g["emp_id"].iloc[0]),
            "work_date": g["work_date"].iloc[0],
            "in_time": in_ts,
            "out_time": out_ts,
            "gate_in": gate_in,
            "gate_out": gate_out,
        }

    rows: list[dict[str, Any]] = []
    for _, g in raw.groupby(["emp_id", "work_date"], as_index=False):
        rows.append(agg(g))
    out = pd.DataFrame(rows)

    out = out.dropna(subset=["in_time", "out_time", "work_date"])
    return out[["emp_id", "work_date", "in_time", "out_time", "gate_in", "gate_out"]].reset_index(drop=True)


def _norm_col(value: Any) -> str:
    s = str(value).strip().lower()
    s = s.replace("\ufeff", "")
    s = s.replace("（", "(").replace("）", ")")
    s = "".join(ch for ch in s if ch not in " \t\n\r")
    return s


def _read_csv_with_fallbacks(data: bytes) -> pd.DataFrame:
    last_err: Exception | None = None
    for enc in ["utf-8-sig", "utf-8", "gb18030", "gbk"]:
        try:
            return pd.read_csv(BytesIO(data), encoding=enc, sep=None, engine="python")
        except Exception as e:
            last_err = e
    raise ValueError(f"CSV 解析失败: {last_err}")


def _coerce_id(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if pd.isna(value):
            return ""
        if float(value).is_integer():
            return str(int(value))
        return str(value)
    if isinstance(value, int):
        return str(value)
    s = str(value).strip()
    if s.lower() == "nan":
        return ""
    if s.endswith(".0") and s.replace(".", "", 1).isdigit():
        try:
            return str(int(float(s)))
        except Exception:
            return s
    return s


def _is_in(text: str) -> bool:
    if "进" in text or "入" in text:
        return True
    if "in" in text:
        return True
    if "上班" in text or "签到" in text:
        return True
    return text in {"i", "enter", "entry"}


def _is_out(text: str) -> bool:
    if "出" in text or "离" in text:
        return True
    if "out" in text:
        return True
    if "下班" in text or "签退" in text:
        return True
    return text in {"o", "exit"}
