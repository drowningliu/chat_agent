"""可选：通过第三方 OpenAI 兼容 API 分析聊天记录（非主流程）。"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

from openai import OpenAI

from app.config_builder.prompts import (
    EXTRACTION_SYSTEM,
    build_image_extraction_prompt,
    build_text_extraction_prompt,
)


def _parse_json_content(content: str) -> dict[str, Any]:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    return json.loads(content)


def analyze_chat_text(
    client: OpenAI,
    model: str,
    chat_text: str,
    scenario_hint: str = "",
) -> dict[str, Any]:
    prompt = build_text_extraction_prompt(chat_text, scenario_hint)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    return _parse_json_content(content)


def _image_content_part(image_bytes: bytes, mime: str = "image/png") -> dict[str, Any]:
    b64 = base64.standard_b64encode(image_bytes).decode("ascii")
    return {
        "type": "image_url",
        "image_url": {"url": f"data:{mime};base64,{b64}"},
    }


def analyze_chat_images(
    client: OpenAI,
    model: str,
    images: list[tuple[bytes, str]],
    scenario_hint: str = "",
) -> dict[str, Any]:
    user_content: list[dict[str, Any]] = [
        {"type": "text", "text": build_image_extraction_prompt(scenario_hint)},
    ]
    for data, mime in images:
        user_content.append(_image_content_part(data, mime))

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    return _parse_json_content(content)
