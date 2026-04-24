import json

import pandas as pd

import streamlit as st

from attendance_tool.analyzer import analyze_suspicious_pairs
from attendance_tool.compact_json import build_compact_json
from attendance_tool.file_upload import (
    EmployeeMapping,
    PunchesDailyMapping,
    PunchesEventMapping,
    build_employee_mapping,
    build_punches_daily_mapping,
    build_punches_event_mapping,
    clean_employees,
    clean_punches_daily,
    clean_punches_event,
    detect_punches_mode,
    read_and_concat_tables,
    read_table_bytes,
)
from attendance_tool.mock_data import load_mock_data
from attendance_tool.report import build_html_report
from attendance_tool.state import get_or_init_state


@st.cache_data(show_spinner=False)
def _read_table_cached(name: str, data: bytes) -> pd.DataFrame:
    return read_table_bytes(name=name, data=data)


@st.cache_data(show_spinner=False)
def _read_and_concat_tables_cached(files: list[dict]) -> pd.DataFrame:
    return read_and_concat_tables(files)


def _opt_index(options: list[str], current: str | None) -> int:
    if current and current in options:
        return options.index(current)
    return 0


def _render_employee_mapping_ui(state: dict, df: pd.DataFrame) -> None:
    cols = [str(c) for c in df.columns]
    suggested_emp_id = None
    suggested_dept = None
    suggested_name = None
    try:
        sug = build_employee_mapping(df)
        suggested_emp_id = sug.emp_id_col
        suggested_dept = sug.dept_col
        suggested_name = sug.name_col
    except Exception:
        pass

    state.setdefault("emp_map_emp_id_col", suggested_emp_id or (cols[0] if cols else ""))
    state.setdefault("emp_map_dept_col", suggested_dept or (cols[0] if cols else ""))
    state.setdefault("emp_map_name_col", suggested_name)

    state["emp_map_emp_id_col"] = st.selectbox(
        "工号列",
        options=cols,
        index=_opt_index(cols, state.get("emp_map_emp_id_col")),
    )
    state["emp_map_dept_col"] = st.selectbox(
        "部门列",
        options=cols,
        index=_opt_index(cols, state.get("emp_map_dept_col")),
    )
    name_options = ["（无）"] + cols
    current_name = state.get("emp_map_name_col") or "（无）"
    state["emp_map_name_col"] = st.selectbox(
        "姓名列（可选）",
        options=name_options,
        index=_opt_index(name_options, current_name),
    )


def _render_punches_mapping_ui(state: dict, df: pd.DataFrame) -> None:
    cols = [str(c) for c in df.columns]
    detected = detect_punches_mode(df)
    mode_ui = st.selectbox(
        "打卡表格式",
        options=["自动识别", "每日汇总（含上班/下班列）", "进出明细（含方向列）"],
        index=0,
    )
    if mode_ui == "进出明细（含方向列）":
        state["punch_mode"] = "event"
    elif mode_ui == "每日汇总（含上班/下班列）":
        state["punch_mode"] = "daily"
    else:
        state["punch_mode"] = detected

    if state["punch_mode"] == "event":
        suggested = None
        try:
            suggested = build_punches_event_mapping(df)
        except Exception:
            pass

        state.setdefault("p_event_emp_id_col", getattr(suggested, "emp_id_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_event_datetime_col", getattr(suggested, "datetime_col", None))
        state.setdefault("p_event_work_date_col", getattr(suggested, "work_date_col", None))
        state.setdefault("p_event_time_col", getattr(suggested, "time_col", None))
        state.setdefault("p_event_direction_col", getattr(suggested, "direction_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_event_gate_col", getattr(suggested, "gate_col", None))

        state["p_event_emp_id_col"] = st.selectbox(
            "工号列",
            options=cols,
            index=_opt_index(cols, state.get("p_event_emp_id_col")),
        )

        dt_options = ["（无）"] + cols
        current_dt = state.get("p_event_datetime_col") or "（无）"
        state["p_event_datetime_col"] = st.selectbox(
            "打卡时间列（优先）",
            options=dt_options,
            index=_opt_index(dt_options, current_dt),
        )

        date_options = ["（无）"] + cols
        current_date = state.get("p_event_work_date_col") or "（无）"
        state["p_event_work_date_col"] = st.selectbox(
            "日期列（可选，配合时刻）",
            options=date_options,
            index=_opt_index(date_options, current_date),
        )

        time_options = ["（无）"] + cols
        current_time = state.get("p_event_time_col") or "（无）"
        state["p_event_time_col"] = st.selectbox(
            "时刻列（可选，配合日期）",
            options=time_options,
            index=_opt_index(time_options, current_time),
        )

        state["p_event_direction_col"] = st.selectbox(
            "方向列（进/出）",
            options=cols,
            index=_opt_index(cols, state.get("p_event_direction_col")),
        )

        gate_options = ["（无）"] + cols
        current_gate = state.get("p_event_gate_col") or "（无）"
        state["p_event_gate_col"] = st.selectbox(
            "出入口列（可选）",
            options=gate_options,
            index=_opt_index(gate_options, current_gate),
        )
    else:
        suggested = None
        try:
            suggested = build_punches_daily_mapping(df)
        except Exception:
            pass

        state.setdefault("p_daily_emp_id_col", getattr(suggested, "emp_id_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_daily_work_date_col", getattr(suggested, "work_date_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_daily_in_time_col", getattr(suggested, "in_time_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_daily_out_time_col", getattr(suggested, "out_time_col", None) or (cols[0] if cols else ""))
        state.setdefault("p_daily_gate_in_col", getattr(suggested, "gate_in_col", None))
        state.setdefault("p_daily_gate_out_col", getattr(suggested, "gate_out_col", None))
        state.setdefault("p_daily_gate_col", getattr(suggested, "gate_col", None))

        state["p_daily_emp_id_col"] = st.selectbox(
            "工号列",
            options=cols,
            index=_opt_index(cols, state.get("p_daily_emp_id_col")),
        )
        state["p_daily_work_date_col"] = st.selectbox(
            "日期列",
            options=cols,
            index=_opt_index(cols, state.get("p_daily_work_date_col")),
        )
        state["p_daily_in_time_col"] = st.selectbox(
            "上班时间列",
            options=cols,
            index=_opt_index(cols, state.get("p_daily_in_time_col")),
        )
        state["p_daily_out_time_col"] = st.selectbox(
            "下班时间列",
            options=cols,
            index=_opt_index(cols, state.get("p_daily_out_time_col")),
        )

        gate_options = ["（无）"] + cols
        state["p_daily_gate_col"] = st.selectbox(
            "出入口列（可选，一列代表进/出）",
            options=gate_options,
            index=_opt_index(gate_options, state.get("p_daily_gate_col") or "（无）"),
        )
        state["p_daily_gate_in_col"] = st.selectbox(
            "入口列（可选）",
            options=gate_options,
            index=_opt_index(gate_options, state.get("p_daily_gate_in_col") or "（无）"),
        )
        state["p_daily_gate_out_col"] = st.selectbox(
            "出口列（可选）",
            options=gate_options,
            index=_opt_index(gate_options, state.get("p_daily_gate_out_col") or "（无）"),
        )


def build_employee_mapping_from_state(state: dict) -> EmployeeMapping:
    emp_id = state.get("emp_map_emp_id_col")
    dept = state.get("emp_map_dept_col")
    name = state.get("emp_map_name_col")
    if not emp_id or not dept:
        raise ValueError("请先完成员工信息表字段映射（至少选择工号列与部门列）")
    if name == "（无）":
        name = None
    return EmployeeMapping(emp_id_col=emp_id, name_col=name, dept_col=dept)


def build_punches_daily_mapping_from_state(state: dict) -> PunchesDailyMapping:
    emp_id = state.get("p_daily_emp_id_col")
    work_date = state.get("p_daily_work_date_col")
    in_time = state.get("p_daily_in_time_col")
    out_time = state.get("p_daily_out_time_col")
    gate = state.get("p_daily_gate_col")
    gate_in = state.get("p_daily_gate_in_col")
    gate_out = state.get("p_daily_gate_out_col")
    gate = gate if gate and gate != "（无）" else None
    gate_in = gate_in if gate_in and gate_in != "（无）" else None
    gate_out = gate_out if gate_out and gate_out != "（无）" else None

    if not emp_id or not work_date or not in_time or not out_time:
        raise ValueError("请先完成打卡记录表字段映射（每日汇总：工号/日期/上班/下班）")
    return PunchesDailyMapping(
        emp_id_col=emp_id,
        work_date_col=work_date,
        in_time_col=in_time,
        out_time_col=out_time,
        gate_in_col=gate_in,
        gate_out_col=gate_out,
        gate_col=gate,
    )


def build_punches_event_mapping_from_state(state: dict) -> PunchesEventMapping:
    emp_id = state.get("p_event_emp_id_col")
    direction = state.get("p_event_direction_col")
    dt = state.get("p_event_datetime_col")
    d = state.get("p_event_work_date_col")
    t = state.get("p_event_time_col")
    gate = state.get("p_event_gate_col")

    if dt == "（无）":
        dt = None
    if d == "（无）":
        d = None
    if t == "（无）":
        t = None
    if gate == "（无）":
        gate = None

    if not emp_id or not direction:
        raise ValueError("请先完成打卡记录表字段映射（进出明细：工号/方向/时间）")
    if not dt and not (d and t):
        raise ValueError("进出明细需要选择打卡时间列，或同时选择日期列+时刻列")

    return PunchesEventMapping(
        emp_id_col=emp_id,
        work_date_col=d,
        time_col=t,
        datetime_col=dt,
        direction_col=direction,
        gate_col=gate,
    )


def _ensure_results(state: dict) -> None:
    if state.get("data_source") == "示例数据":
        employees, punches = load_mock_data(state["mock_dataset"])
    else:
        employees_files = state.get("employees_files") or []
        punches_files = state.get("punches_files") or []
        if not employees_files or not punches_files:
            raise ValueError("请先上传员工信息表与打卡记录表")

        employees_raw = _read_and_concat_tables_cached(employees_files)
        punches_raw = _read_and_concat_tables_cached(punches_files)

        try:
            emp_mapping = build_employee_mapping_from_state(state)
        except Exception:
            emp_mapping = build_employee_mapping(employees_raw)
        employees = clean_employees(employees_raw, emp_mapping)

        punch_mode = state.get("punch_mode") or detect_punches_mode(punches_raw)
        if punch_mode == "event":
            try:
                p_map = build_punches_event_mapping_from_state(state)
            except Exception:
                p_map = build_punches_event_mapping(punches_raw)
            punches = clean_punches_event(punches_raw, p_map)
        else:
            try:
                p_map = build_punches_daily_mapping_from_state(state)
            except Exception:
                p_map = build_punches_daily_mapping(punches_raw)
            punches = clean_punches_daily(punches_raw, p_map)

    result = analyze_suspicious_pairs(
        employees=employees,
        punches=punches,
        time_threshold_minutes=int(state["time_threshold_minutes"]),
        similarity_threshold=float(state["similarity_threshold"]),
        min_shared_days=int(state["min_shared_days"]),
    )
    state["result"] = result


st.set_page_config(page_title="考勤异常比对分析工具", layout="wide")
state = get_or_init_state(st.session_state)

with st.sidebar:
    st.markdown("### 数据源")
    state["data_source"] = st.radio(
        "模式",
        options=["上传文件", "示例数据"],
        index=0 if state.get("data_source") != "示例数据" else 1,
    )
    if state["data_source"] == "示例数据":
        state["mock_dataset"] = st.selectbox(
            "示例数据集",
            options=["基础样例", "强可疑样例"],
            index=0 if state["mock_dataset"] == "基础样例" else 1,
        )
    else:
        emp_files = st.file_uploader(
            "员工信息表（xlsx/csv，可多选）",
            type=["xlsx", "xls", "csv"],
            accept_multiple_files=True,
            key="employees_uploader",
        )
        punch_files = st.file_uploader(
            "打卡记录表（xlsx/csv，可多选）",
            type=["xlsx", "xls", "csv"],
            accept_multiple_files=True,
            key="punches_uploader",
        )

        emp_selected = emp_files or []
        punch_selected = punch_files or []
        st.caption(f"已选择：员工表 {len(emp_selected)} 个｜打卡表 {len(punch_selected)} 个")

        if emp_files is not None:
            state["employees_files"] = [{"name": f.name, "bytes": f.getvalue()} for f in emp_selected]
        if punch_files is not None:
            state["punches_files"] = [{"name": f.name, "bytes": f.getvalue()} for f in punch_selected]

        if state.get("employees_files"):
            employees_preview = _read_and_concat_tables_cached(state["employees_files"])
            with st.expander("预览：员工信息表（前 10 行）", expanded=False):
                st.dataframe(employees_preview.head(10), use_container_width=True)
            with st.expander("字段映射：员工信息表", expanded=False):
                _render_employee_mapping_ui(state, employees_preview)

        if state.get("punches_files"):
            punches_preview = _read_and_concat_tables_cached(state["punches_files"])
            with st.expander("预览：打卡记录表（前 10 行）", expanded=False):
                st.dataframe(punches_preview.head(10), use_container_width=True)
            with st.expander("字段映射：打卡记录表", expanded=False):
                _render_punches_mapping_ui(state, punches_preview)

    st.markdown("### 参数")
    state["time_threshold_minutes"] = st.number_input(
        "时间差阈值（分钟）",
        min_value=0,
        max_value=120,
        step=1,
        value=int(state["time_threshold_minutes"]),
    )
    state["similarity_threshold"] = st.slider(
        "相似度阈值（%）",
        min_value=0,
        max_value=100,
        step=1,
        value=int(round(float(state["similarity_threshold"]) * 100)),
    )
    state["similarity_threshold"] = float(state["similarity_threshold"]) / 100.0
    state["min_shared_days"] = st.number_input(
        "最少共同工作日",
        min_value=1,
        max_value=60,
        step=1,
        value=int(state["min_shared_days"]),
    )

    col_a, col_b = st.columns(2)
    run_disabled = False
    if state.get("data_source") == "上传文件":
        has_emp = len(st.session_state.get("employees_uploader") or []) > 0
        has_punch = len(st.session_state.get("punches_uploader") or []) > 0
        run_disabled = not (has_emp and has_punch)
    run = col_a.button("开始比对", type="primary", use_container_width=True, disabled=run_disabled)
    reset = col_b.button("重置结果", use_container_width=True)

    if reset:
        state["result"] = None

st.title("工作台（比对运行）")
st.caption("上传员工信息表与打卡记录表后，按规则对同部门员工做两两相似度比对，输出可疑配对与逐日明细。")

if run:
    with st.spinner("正在比对…"):
        state["result"] = None
        try:
            _ensure_results(state)
        except Exception as e:
            st.error(str(e))
            st.stop()

if state["result"] is None:
    st.info("请在左侧选择数据源并点击“开始比对”。")
    st.stop()

result = state["result"]

summary = result["summary"]
col1, col2, col3, col4 = st.columns(4)
col1.metric("总员工数", summary["total_employees"])
col2.metric("比对组合数", summary["total_pairs_compared"])
col3.metric("满足共同工作日组合数", summary["pairs_with_enough_shared_days"])
col4.metric("可疑对数", summary["suspicious_pairs_count"])

st.markdown("---")
st.subheader("可疑匹配对")

pairs = result["suspicious_pairs"]
if len(pairs) == 0:
    st.info("未发现满足阈值的可疑对。可尝试降低相似度阈值或时间差阈值。")
else:
    st.dataframe(
        [
            {
                "部门": p["dept"],
                "员工A": f"{p['a']['name']}({p['a']['emp_id']})",
                "员工B": f"{p['b']['name']}({p['b']['emp_id']})",
                "相似度": f"{p['similarity'] * 100:.0f}%",
                "共同工作日": p["shared_days"],
                "高度相似天数": p["similar_days"],
                "风险等级": p["risk_level"],
                "典型行为": p["typical_behavior"],
            }
            for p in pairs
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### 逐日比对详情")
    for p in pairs[:20]:
        title = (
            f"{p['dept']}｜{p['a']['name']}({p['a']['emp_id']})"
            f"  vs  {p['b']['name']}({p['b']['emp_id']})"
            f"｜相似度 {p['similarity'] * 100:.0f}%｜{p['risk_level']}"
        )
        with st.expander(title):
            st.write(p["typical_behavior"])
            st.dataframe(p["daily"], use_container_width=True, hide_index=True)

st.markdown("---")
st.subheader("AI 分析要点（占位）")
st.write(
    "这里展示 AI 输出位置。MVP 阶段使用规则化文案占位；正式接入时仅向 AI 发送精简 JSON（不包含原始打卡明细）。"
)

compact = build_compact_json(result=result, sample_size=int(state.get("compact_sample_size", 50)))
compact_str = json.dumps(compact, ensure_ascii=False, indent=2)
st.code(compact_str, language="json")

st.download_button(
    "下载精简 JSON",
    data=compact_str.encode("utf-8"),
    file_name="attendance_compact.json",
    mime="application/json",
    use_container_width=True,
)

st.subheader("一键生成 HTML 报告")
html = build_html_report(result=result, compact_json=compact)
st.download_button(
    "下载 HTML 报告",
    data=html.encode("utf-8"),
    file_name="attendance_report.html",
    mime="text/html",
    use_container_width=True,
)
