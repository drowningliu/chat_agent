"""业务场景加载与管理。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = ROOT / "data" / "scenarios"


@dataclass
class Scenario:
    id: str
    meta: dict
    job: dict
    form_fields: list[dict]
    few_shots: list[dict]
    registration_template: str
    path: Path

    @property
    def title(self) -> str:
        return self.meta.get("title") or self.job.get("title", self.id)

    @property
    def role_name(self) -> str:
        return self.meta.get("role_name", "招聘顾问")

    @property
    def greeting(self) -> str:
        return (self.meta.get("greeting") or "").strip()

    @property
    def registration_title(self) -> str:
        return self.meta.get("registration_title", f"{self.title}报名信息")


def list_scenarios() -> list[str]:
    if not SCENARIOS_DIR.exists():
        return []
    ids = []
    for path in sorted(SCENARIOS_DIR.iterdir()):
        if path.is_dir() and (path / "meta.yaml").exists():
            ids.append(path.name)
    return ids


def load_scenario(scenario_id: str) -> Scenario:
    base = SCENARIOS_DIR / scenario_id
    if not base.exists():
        raise FileNotFoundError(f"场景不存在: {scenario_id}")

    with (base / "meta.yaml").open(encoding="utf-8") as f:
        meta = yaml.safe_load(f) or {}
    meta["id"] = scenario_id

    with (base / "job.json").open(encoding="utf-8") as f:
        job = json.load(f)

    with (base / "form_fields.yaml").open(encoding="utf-8") as f:
        form_data = yaml.safe_load(f) or {}
    form_fields = form_data.get("fields", [])

    few_shots = []
    few_shot_path = base / "few_shot.json"
    if few_shot_path.exists():
        with few_shot_path.open(encoding="utf-8") as f:
            few_shots = json.load(f)

    template_path = base / "registration_template.txt"
    registration_template = template_path.read_text(encoding="utf-8").strip() if template_path.exists() else ""

    return Scenario(
        id=scenario_id,
        meta=meta,
        job=job,
        form_fields=form_fields,
        few_shots=few_shots,
        registration_template=registration_template,
        path=base,
    )


def scenario_label(scenario_id: str) -> str:
    try:
        sc = load_scenario(scenario_id)
        return f"{sc.title}（{sc.role_name}）"
    except FileNotFoundError:
        return scenario_id


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\u4e00-\u9fff]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    if not text or re.match(r"^[\u4e00-\u9fff_]+$", text):
        # 纯中文时用拼音替代不现实，保留中文或转拼音 - use simple approach: if only chinese, use hash or manual
        if re.search(r"[\u4e00-\u9fff]", text):
            # keep ascii parts, for chinese titles user should edit id
            text = re.sub(r"[^\w]", "", text) or "scenario"
    return text[:48] or "scenario"
