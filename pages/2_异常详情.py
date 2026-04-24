import json

import streamlit as st

from attendance_tool.compact_json import build_compact_json_for_view
from attendance_tool.state import get_or_init_state


st.set_page_config(page_title="异常详情｜考勤异常比对分析工具", layout="wide")
state = get_or_init_state(st.session_state)

st.title("异常详情")
st.caption("对可疑匹配对进行筛选、查看逐日比对明细，并导出当前视图的精简 JSON。")

result = state.get("result")
if not result:
    st.info("请先在工作台运行一次比对。")
    st.stop()

pairs = result["suspicious_pairs"]
if len(pairs) == 0:
    st.info("当前结果没有可疑对。")
    st.stop()

depts = sorted({p["dept"] for p in pairs})
risks = ["低", "中", "高"]

with st.sidebar:
    selected_dept = st.selectbox("部门", options=["全部"] + depts, index=0)
    selected_risk = st.selectbox("风险等级", options=["全部"] + risks, index=0)
    min_similarity = st.slider("最小相似度（%）", 0, 100, 60, 1)

filtered = []
for p in pairs:
    if selected_dept != "全部" and p["dept"] != selected_dept:
        continue
    if selected_risk != "全部" and p["risk_level"] != selected_risk:
        continue
    if p["similarity"] * 100 < float(min_similarity):
        continue
    filtered.append(p)

st.subheader("可疑对列表")
st.dataframe(
    [
        {
            "部门": p["dept"],
            "员工A": f"{p['a']['name']}({p['a']['emp_id']})",
            "员工B": f"{p['b']['name']}({p['b']['emp_id']})",
            "相似度": f"{p['similarity'] * 100:.0f}%",
            "共同工作日": p["shared_days"],
            "风险等级": p["risk_level"],
            "典型行为": p["typical_behavior"],
        }
        for p in filtered
    ],
    use_container_width=True,
    hide_index=True,
)

compact = build_compact_json_for_view(
    result=result,
    pairs_view=filtered,
    sample_size=int(state.get("compact_sample_size", 50)),
)
compact_str = json.dumps(compact, ensure_ascii=False, indent=2)

st.markdown("---")
st.subheader("精简 JSON（按当前筛选导出）")
st.code(compact_str, language="json")
st.download_button(
    "下载精简 JSON",
    data=compact_str.encode("utf-8"),
    file_name="attendance_compact_filtered.json",
    mime="application/json",
    use_container_width=True,
)

options = [
    f"{p['dept']}｜{p['a']['name']}({p['a']['emp_id']}) vs {p['b']['name']}({p['b']['emp_id']})"
    for p in filtered
]

st.markdown("---")
st.subheader("逐日详情")

idx = st.selectbox("选择一对员工", options=list(range(len(options))), format_func=lambda i: options[i])
pair = filtered[idx]

col1, col2, col3 = st.columns(3)
col1.metric("相似度", f"{pair['similarity'] * 100:.0f}%")
col2.metric("共同工作日", pair["shared_days"])
col3.metric("风险等级", pair["risk_level"])

st.write(pair["typical_behavior"])
st.dataframe(pair["daily"], use_container_width=True, hide_index=True)
