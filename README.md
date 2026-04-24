# 考勤异常比对分析工具（MVP）

## 运行

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## 功能（MVP）

- 三页：工作台（首页）/ 异常详情 / 设置
- 支持上传一个或多个考勤列表跑比对（也可切换示例数据）
- 同一工号同一日期：取最早/最晚打卡时间作为上班/下班
- 对不同工号做两两比对、共同工作日、进出时间差阈值、相似度阈值
- 展示：KPI、可疑对列表、逐日详情、AI 分析要点（占位）
- 导出：精简 JSON、HTML 报告

## 目录

- `streamlit_app.py`：工作台（首页）
- `pages/`：异常详情、设置
- `attendance_tool/`：数据与算法、报告生成
- `tests/`：最小化单元测试
