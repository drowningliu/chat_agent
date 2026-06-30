"""从用户消息中抽取登记字段。"""

from __future__ import annotations

import json
import re

from openai import OpenAI

from app.scenario import Scenario

PHONE_RE = re.compile(r"1[3-9]\d{9}")
ID_CARD_RE = re.compile(r"\d{17}[\dXx]|\d{15}")


def _clean(value: str) -> str:
    return value.strip().strip("：:").strip()


def build_label_patterns(form_fields: list[dict]) -> dict[str, re.Pattern[str]]:
    patterns: dict[str, re.Pattern[str]] = {}
    for field in form_fields:
        key = field["key"]
        label = re.escape(field["label"])
        patterns[key] = re.compile(rf"(?:{label})[:：\s]*([^\n,，;；]+)")
    return patterns


def extract_by_rules(text: str, scenario: Scenario) -> dict[str, str]:
    patterns = build_label_patterns(scenario.form_fields)
    found: dict[str, str] = {}
    for key, pattern in patterns.items():
        match = pattern.search(text)
        if match:
            found[key] = _clean(match.group(1))

    phone_match = PHONE_RE.search(text)
    if phone_match and "phone" not in found:
        found["phone"] = phone_match.group(0)

    id_match = ID_CARD_RE.search(text)
    if id_match and "id_card" not in found:
        found["id_card"] = id_match.group(0).upper()

    return found


def extract_by_llm(
    client: OpenAI,
    model: str,
    scenario: Scenario,
    text: str,
    existing: dict[str, str],
) -> dict[str, str]:
    field_desc = "\n".join(f"- {f['key']}: {f['label']}" for f in scenario.form_fields)
    prompt = f"""从求职者消息中提取报名字段，只输出 JSON 对象，不要其它文字。
已知已填字段：{json.dumps(existing, ensure_ascii=False)}
字段说明：
{field_desc}

用户消息：
{text}

规则：只提取消息中明确出现的信息；没有的字段不要猜。值用字符串。"""

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是信息抽取助手，只返回合法 JSON 对象。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        data = json.loads(content)
        return {k: str(v).strip() for k, v in data.items() if v}
    except Exception:
        return {}


def merge_fields(existing: dict[str, str], new_fields: dict[str, str]) -> dict[str, str]:
    merged = dict(existing)
    for key, value in new_fields.items():
        if value:
            merged[key] = value
    return merged


def missing_fields(scenario: Scenario, collected: dict[str, str]) -> list[str]:
    return [
        f["label"]
        for f in scenario.form_fields
        if f.get("required", True) and not collected.get(f["key"])
    ]
