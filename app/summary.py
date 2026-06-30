"""生成 HR 汇总文本。"""

from __future__ import annotations

from datetime import datetime

from app.scenario import Scenario


def build_summary(scenario: Scenario, collected: dict[str, str], consult_notes: str = "") -> str:
    lines = [
        "========== 求职登记汇总 ==========",
        f"岗位：{scenario.title}",
        f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
    ]

    for field in scenario.form_fields:
        key = field["key"]
        label = field["label"]
        value = collected.get(key, "（未填）")
        lines.append(f"{label}：{value}")

    if consult_notes:
        lines.extend(["", f"咨询摘要：{consult_notes}"])

    lines.append("==================================")
    return "\n".join(lines)
