"""LLM 对话生成。"""

from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from app.knowledge import format_job_facts
from app.scenario import Scenario
from app.state import ChatState, Session


def build_system_prompt(
    scenario: Scenario,
    session: Session,
    action_hint: str,
    missing: list[str],
) -> str:
    few_shot_text = "\n\n".join(
        f"【参考语气-{i + 1}】{ex.get('note', '')}\n"
        f"求职者：{ex['user']}\n"
        f"顾问（仅供参考，勿照抄）：{ex['assistant']}"
        for i, ex in enumerate(scenario.few_shots)
    )

    collected_text = json.dumps(session.collected, ensure_ascii=False) if session.collected else "（暂无）"
    missing_text = "、".join(missing) if missing else "无"
    answer_scope = "、".join(scenario.meta.get("answer_scope", ["职位说明", "薪资", "工时", "食宿", "地点", "面试与报名"]))
    style_notes = "\n".join(f"- {s}" for s in scenario.meta.get("style_notes", ["口语化、亲切、简短自然"]))
    conversation_rules = scenario.meta.get("conversation_rules", [])
    rules_text = "\n".join(f"- {r}" for r in conversation_rules) if conversation_rules else ""

    rules_block = f"\n## 对话纪律\n{rules_text}\n" if rules_text else ""

    return f"""你是{scenario.role_name}，与求职者沟通，岗位为「{scenario.title}」。

## 背景
{scenario.meta.get('background', '对方已通过招聘渠道了解岗位并留下联系方式。')}

## 你能回答的范围
{answer_scope}

## 语气与风格
{style_notes}
- 下方「参考对话」只用于学习语气和处理思路，必须根据当前上下文重新组织语言，禁止生硬照搬
{rules_block}
## 硬性规则
- 薪资、工时、地点、条件等事实必须严格依据【岗位事实】，不能编造
- 不要承诺资料中未写明的内容
- 不要一次堆砌过多信息
- 不要用「还有其他想了解的吗」「方便的话」「加个微信约时间」等主动推销式收尾（除非当前阶段明确要求约面试/换微信）
- 当前阶段：{session.state.value}
- 本轮行动提示：{action_hint}

## 岗位事实
{format_job_facts(scenario)}

## 登记进度
已收集：{collected_text}
仍缺字段：{missing_text}

## 参考对话（语气与思路参考，勿照抄原文）
{few_shot_text or '（暂无参考对话，保持专业亲切的招聘顾问语气）'}
"""


def generate_reply(
    client: OpenAI,
    model: str,
    scenario: Scenario,
    session: Session,
    history: list[dict[str, str]],
    user_message: str,
    action_hint: str,
    missing: list[str],
) -> str:
    messages: list[dict[str, str]] = [
        {"role": "system", "content": build_system_prompt(scenario, session, action_hint, missing)},
    ]
    for msg in history[-12:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
    )
    return (response.choices[0].message.content or "").strip()


def post_process_reply(scenario: Scenario, session: Session, reply: str) -> str:
    if session.state != ChatState.COLLECT or session.form_sent:
        return reply
    if scenario.meta.get("auto_send_form") is False:
        return reply
    session.form_sent = True
    template = scenario.registration_template
    if template and template not in reply:
        reply = f"{reply}\n\n{template}"
    return reply


def make_client(api_key: str, base_url: str | None) -> OpenAI:
    kwargs: dict[str, Any] = {"api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(**kwargs)
