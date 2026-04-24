from __future__ import annotations

import json


def build_html_report(*, result: dict, compact_json: dict) -> str:
    summary = result["summary"]
    pairs = result["suspicious_pairs"]
    compact_str = json.dumps(compact_json, ensure_ascii=False, indent=2)

    rows = []
    for p in pairs:
        key = f"{p['dept']}｜{p['a']['name']}({p['a']['emp_id']}) vs {p['b']['name']}({p['b']['emp_id']})"
        daily_html = _daily_table(p["daily"])
        rows.append(
            f"""
            <details class="pair">
              <summary>
                <span class="k">{_escape(key)}</span>
                <span class="pill">相似度 {p['similarity'] * 100:.0f}%</span>
                <span class="pill">共同 {p['shared_days']} 天</span>
                <span class="pill pill-{_risk_class(p['risk_level'])}">风险 {p['risk_level']}</span>
              </summary>
              <div class="meta">{_escape(p['typical_behavior'])}</div>
              {daily_html}
            </details>
            """
        )

    pairs_html = "\n".join(rows) if rows else "<div class=\"empty\">未发现可疑对</div>"

    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>考勤异常比对分析工具｜报告</title>
    <style>
      :root {{
        --bg: #0B1220;
        --card: rgba(255,255,255,0.06);
        --text: rgba(255,255,255,0.92);
        --muted: rgba(255,255,255,0.68);
        --border: rgba(255,255,255,0.12);
        --primary: #2563EB;
        --danger: #DC2626;
        --warning: #F59E0B;
        --success: #16A34A;
      }}
      body {{ margin: 0; background: var(--bg); color: var(--text); font-family: -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif; }}
      .wrap {{ max-width: 1200px; margin: 0 auto; padding: 24px; }}
      h1 {{ margin: 0 0 8px 0; font-size: 24px; }}
      .sub {{ color: var(--muted); margin: 0 0 20px 0; }}
      .grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 16px 0 20px 0; }}
      .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px; }}
      .kpi-label {{ color: var(--muted); font-size: 12px; margin-bottom: 6px; }}
      .kpi-val {{ font-size: 20px; font-weight: 650; }}
      .section-title {{ margin: 18px 0 10px 0; font-size: 16px; }}
      details.pair {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 12px 12px; margin: 10px 0; }}
      details.pair summary {{ cursor: pointer; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
      details.pair summary::-webkit-details-marker {{ display: none; }}
      .pill {{ display: inline-flex; align-items: center; padding: 4px 8px; border-radius: 999px; font-size: 12px; border: 1px solid var(--border); color: var(--muted); }}
      .pill-high {{ border-color: rgba(220,38,38,0.45); color: rgba(255,255,255,0.9); }}
      .pill-mid {{ border-color: rgba(245,158,11,0.45); color: rgba(255,255,255,0.9); }}
      .pill-low {{ border-color: rgba(22,163,74,0.45); color: rgba(255,255,255,0.9); }}
      .meta {{ color: var(--muted); margin: 10px 0 12px 0; }}
      table {{ width: 100%; border-collapse: collapse; overflow: hidden; border-radius: 12px; }}
      th, td {{ border-bottom: 1px solid var(--border); padding: 8px 10px; font-size: 12px; text-align: left; }}
      th {{ color: rgba(255,255,255,0.8); font-weight: 650; background: rgba(255,255,255,0.05); }}
      tr:hover td {{ background: rgba(255,255,255,0.04); }}
      .json {{ background: rgba(0,0,0,0.25); border: 1px solid var(--border); border-radius: 14px; padding: 12px; overflow: auto; font-family: ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono","Courier New",monospace; font-size: 12px; color: rgba(255,255,255,0.85); }}
      .empty {{ color: var(--muted); padding: 14px; border: 1px dashed var(--border); border-radius: 14px; }}
      @media (max-width: 960px) {{
        .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      }}
      @media (max-width: 540px) {{
        .grid {{ grid-template-columns: 1fr; }}
      }}
    </style>
  </head>
  <body>
    <div class="wrap">
      <h1>考勤异常比对分析工具｜报告</h1>
      <p class="sub">此报告由 MVP 版本生成。AI 仅接收精简 JSON（不包含原始打卡明细）。</p>

      <div class="grid">
        <div class="card"><div class="kpi-label">总员工数</div><div class="kpi-val">{summary['total_employees']}</div></div>
        <div class="card"><div class="kpi-label">比对组合数</div><div class="kpi-val">{summary['total_pairs_compared']}</div></div>
        <div class="card"><div class="kpi-label">满足共同工作日组合数</div><div class="kpi-val">{summary['pairs_with_enough_shared_days']}</div></div>
        <div class="card"><div class="kpi-label">可疑对数</div><div class="kpi-val">{summary['suspicious_pairs_count']}</div></div>
      </div>

      <div class="section-title">可疑匹配对（可展开查看逐日明细）</div>
      {pairs_html}

      <div class="section-title">精简 JSON（供 AI 分析）</div>
      <pre class="json">{_escape(compact_str)}</pre>
    </div>
  </body>
</html>
"""


def _risk_class(level: str) -> str:
    if level == "高":
        return "high"
    if level == "中":
        return "mid"
    return "low"


def _daily_table(rows: list[dict]) -> str:
    if not rows:
        return ""
    cols = [
        "日期",
        "A上班",
        "B上班",
        "上班差(分)",
        "A下班",
        "B下班",
        "下班差(分)",
        "A入口",
        "B入口",
        "A出口",
        "B出口",
        "相似",
    ]
    th = "".join([f"<th>{_escape(c)}</th>" for c in cols])
    trs = []
    for r in rows:
        tds = "".join([f"<td>{_escape(str(r.get(c, '')))}</td>" for c in cols])
        trs.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def _escape(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )

