"""校验 data/scenarios/{id}/ 场景配置是否完整。"""

from __future__ import annotations

from pathlib import Path

import yaml

from app.config_builder.prompts import SCENARIO_FILES
from app.scenario import SCENARIOS_DIR, list_scenarios


def validate_scenario(scenario_id: str) -> list[str]:
    errors: list[str] = []
    base = SCENARIOS_DIR / scenario_id

    if not base.is_dir():
        return [f"场景目录不存在: {base}"]

    for name in SCENARIO_FILES:
        if not (base / name).exists():
            errors.append(f"缺少文件: {name}")

    if errors:
        return errors

    try:
        with (base / "meta.yaml").open(encoding="utf-8") as f:
            meta = yaml.safe_load(f) or {}
        for key in ("title", "role_name", "greeting"):
            if not meta.get(key):
                errors.append(f"meta.yaml 缺少必填字段: {key}")
    except Exception as exc:
        errors.append(f"meta.yaml 解析失败: {exc}")

    try:
        with (base / "form_fields.yaml").open(encoding="utf-8") as f:
            form = yaml.safe_load(f) or {}
        fields = form.get("fields", [])
        if not fields:
            errors.append("form_fields.yaml 的 fields 为空")
        for i, field in enumerate(fields):
            if not field.get("key") or not field.get("label"):
                errors.append(f"form_fields[{i}] 缺少 key 或 label")
    except Exception as exc:
        errors.append(f"form_fields.yaml 解析失败: {exc}")

    template = (base / "registration_template.txt").read_text(encoding="utf-8").strip()
    if not template:
        errors.append("registration_template.txt 为空")

    return errors


def validate_all() -> dict[str, list[str]]:
    return {sid: validate_scenario(sid) for sid in list_scenarios()}


def main() -> None:
    import sys

    targets = sys.argv[1:] or list_scenarios()
    if not targets:
        print("暂无场景可校验")
        return

    ok = True
    for sid in targets:
        errs = validate_scenario(sid)
        if errs:
            ok = False
            print(f"[FAIL] {sid}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"[OK] {sid}")

    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
