"""岗位事实格式化等工具。"""

from __future__ import annotations

from app.scenario import Scenario


def format_job_facts(scenario: Scenario) -> str:
    job = scenario.job
    if job.get("facts_text"):
        return job["facts_text"].strip()

    lines = [f"岗位：{job.get('title', scenario.title)}"]

    if job.get("work_desc"):
        lines.append(f"工作说明：{job['work_desc']}")

    salary = job.get("salary")
    if isinstance(salary, dict) and salary:
        intern = salary.get("intern", "")
        regular = salary.get("regular", "")
        if intern or regular:
            lines.append(f"薪资：{intern}；转正后{regular}".strip("；"))

    shift = job.get("shift")
    if isinstance(shift, dict) and shift:
        parts = [shift.get("type", ""), shift.get("rest", ""), shift.get("off_time", "")]
        parts = [p for p in parts if p]
        if parts:
            off = shift.get("off_time", "")
            line = f"班次：{'，'.join(p for p in [shift.get('type'), shift.get('rest')] if p)}"
            if off:
                line += f"，{off}下班"
            lines.append(line)

    if job.get("pay_rule"):
        lines.append(f"结算：{job['pay_rule']}")
    if job.get("min_duration"):
        lines.append(f"工期：{job['min_duration']}")
    if job.get("benefits"):
        lines.append(f"食宿：{'、'.join(job['benefits'])}")

    req = job.get("requirements")
    if isinstance(req, dict) and req:
        req_parts = [str(v) for v in req.values() if v]
        if req_parts:
            lines.append(f"条件：{'；'.join(req_parts)}")

    loc = job.get("location")
    if isinstance(loc, dict) and loc.get("name"):
        addr = loc.get("address", "")
        lines.append(f"地点：{loc['name']}" + (f"（{addr}）" if addr else ""))

    if job.get("tips"):
        lines.append(f"温馨提示：{'；'.join(job['tips'])}")

    return "\n".join(lines)
