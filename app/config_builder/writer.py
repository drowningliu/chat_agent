"""场景配置写入磁盘。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from app.scenario import SCENARIOS_DIR, slugify


def merge_analysis_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    if not results:
        return {}
    merged = results[0]
    for item in results[1:]:
        merged.setdefault("few_shots", []).extend(item.get("few_shots", []))
        job = merged.setdefault("job", {})
        for k, v in item.get("job", {}).items():
            if k not in job or not job[k]:
                job[k] = v
        existing_keys = {f["key"] for f in merged.get("form_fields", [])}
        for field in item.get("form_fields", []):
            if field.get("key") not in existing_keys:
                merged.setdefault("form_fields", []).append(field)
                existing_keys.add(field["key"])
        if item.get("registration_template"):
            merged["registration_template"] = item["registration_template"]
    return merged


def normalize_config(raw: dict[str, Any], scenario_id: str | None = None) -> dict[str, Any]:
    meta = raw.get("meta", {})
    job = raw.get("job", {})

    sid = scenario_id or meta.get("id") or slugify(meta.get("title", "scenario"))
    meta["id"] = sid
    job["job_id"] = sid
    if "title" not in job and meta.get("title"):
        job["title"] = meta["title"]

    return {
        "meta": meta,
        "job": job,
        "form_fields": raw.get("form_fields", []),
        "few_shots": raw.get("few_shots", []),
        "registration_template": raw.get("registration_template", ""),
    }


def save_scenario(config: dict[str, Any], overwrite: bool = False) -> Path:
    meta = config["meta"]
    scenario_id = meta["id"]
    base = SCENARIOS_DIR / scenario_id

    if base.exists() and not overwrite:
        raise FileExistsError(f"场景 {scenario_id} 已存在，请指定 overwrite=True 或修改 ID")

    base.mkdir(parents=True, exist_ok=True)

    meta_to_save = {k: v for k, v in meta.items() if k != "id"}
    with (base / "meta.yaml").open("w", encoding="utf-8") as f:
        yaml.dump(meta_to_save, f, allow_unicode=True, sort_keys=False)

    with (base / "job.json").open("w", encoding="utf-8") as f:
        json.dump(config["job"], f, ensure_ascii=False, indent=2)

    with (base / "form_fields.yaml").open("w", encoding="utf-8") as f:
        yaml.dump({"fields": config["form_fields"]}, f, allow_unicode=True, sort_keys=False)

    with (base / "few_shot.json").open("w", encoding="utf-8") as f:
        json.dump(config["few_shots"], f, ensure_ascii=False, indent=2)

    template = config.get("registration_template", "")
    if not template and config.get("form_fields"):
        title = meta.get("registration_title", f"{meta.get('title', '')}报名信息")
        lines = [title] + [f"{f['label']}:" for f in config["form_fields"]]
        template = "\n".join(lines)
    (base / "registration_template.txt").write_text(template.strip() + "\n", encoding="utf-8")

    return base
