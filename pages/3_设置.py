import streamlit as st

from attendance_tool.state import get_or_init_state


st.set_page_config(page_title="设置｜考勤异常比对分析工具", layout="wide")
state = get_or_init_state(st.session_state)

st.title("设置")
st.caption("配置比对参数与输出口径。数据源（上传文件/示例数据）在工作台页面选择。")

with st.form("settings_form"):
    st.subheader("比对参数")
    time_threshold_minutes = st.number_input(
        "时间差阈值（分钟）",
        min_value=0,
        max_value=120,
        step=1,
        value=int(state["time_threshold_minutes"]),
    )
    similarity_threshold = st.slider(
        "相似度阈值（%）",
        min_value=0,
        max_value=100,
        step=1,
        value=int(round(float(state["similarity_threshold"]) * 100)),
    )
    min_shared_days = st.number_input(
        "最少共同工作日",
        min_value=1,
        max_value=60,
        step=1,
        value=int(state["min_shared_days"]),
    )

    st.subheader("精简 JSON 输出口径")
    sample_size = st.number_input("异常样本数（TopN）", min_value=5, max_value=200, value=50, step=5)
    submitted = st.form_submit_button("保存设置", type="primary")

if submitted:
    state["time_threshold_minutes"] = int(time_threshold_minutes)
    state["similarity_threshold"] = float(similarity_threshold) / 100.0
    state["min_shared_days"] = int(min_shared_days)
    state["compact_sample_size"] = int(sample_size)
    st.success("已保存。返回工作台后重新运行比对即可生效。")

