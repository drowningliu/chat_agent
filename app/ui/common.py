"""Streamlit 共享组件与状态。"""

from __future__ import annotations

import os
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from app.agent import generate_reply, make_client, post_process_reply
from app.extractor import extract_by_llm, extract_by_rules, merge_fields, missing_fields
from app.knowledge import format_job_facts
from app.scenario import Scenario, list_scenarios, load_scenario, scenario_label
from app.state import Session, update_session
from app.summary import build_summary

load_dotenv()

DEFAULT_API_KEY = os.getenv("OPENAI_API_KEY", "")
DEFAULT_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def render_llm_config() -> tuple[str, str, str]:
    api_key = st.text_input("API Key", value=DEFAULT_API_KEY, type="password", key="llm_api_key")
    base_url = st.text_input("Base URL", value=DEFAULT_BASE_URL, key="llm_base_url")
    model = st.text_input("Model", value=DEFAULT_MODEL, key="llm_model")
    return api_key, base_url, model


def render_scenario_selector(key: str = "scenario_id") -> str:
    scenarios = list_scenarios()
    if not scenarios:
        st.error("暂无业务场景，请先在「场景导入」页创建。")
        st.stop()

    labels = {sid: scenario_label(sid) for sid in scenarios}
    default = st.session_state.get(key, scenarios[0])
    if default not in scenarios:
        default = scenarios[0]

    selected = st.selectbox(
        "业务场景 / 聊天角色",
        options=scenarios,
        format_func=lambda x: labels[x],
        index=scenarios.index(default),
        key=key,
    )
    return selected


def _chat_store() -> dict[str, Any]:
    if "chat_by_scenario" not in st.session_state:
        st.session_state.chat_by_scenario = {}
    return st.session_state.chat_by_scenario


def get_scenario_chat(scenario: Scenario) -> dict[str, Any]:
    store = _chat_store()
    if scenario.id not in store:
        greeting = scenario.greeting or (
            f"你好，我是{scenario.role_name}。"
            f"你已经在招聘渠道了解过「{scenario.title}」了，有啥想了解的可以直接问。"
        )
        store[scenario.id] = {
            "session": Session(),
            "messages": [{"role": "assistant", "content": greeting}],
            "summary": "",
        }
    return store[scenario.id]


def reset_scenario_chat(scenario: Scenario) -> None:
    greeting = scenario.greeting or (
        f"你好，我是{scenario.role_name}。"
        f"你已经在招聘渠道了解过「{scenario.title}」了，有啥想了解的可以直接问。"
    )
    _chat_store()[scenario.id] = {
        "session": Session(),
        "messages": [{"role": "assistant", "content": greeting}],
        "summary": "",
    }


def process_user_message(
    scenario: Scenario,
    chat: dict[str, Any],
    user_text: str,
    api_key: str,
    base_url: str,
    model: str,
) -> str:
    session: Session = chat["session"]
    history = chat["messages"]

    if session.state.value == "collect":
        rule_fields = extract_by_rules(user_text, scenario)
        session.collected = merge_fields(session.collected, rule_fields)
        if api_key:
            client = make_client(api_key, base_url or None)
            llm_fields = extract_by_llm(client, model, scenario, user_text, session.collected)
            session.collected = merge_fields(session.collected, llm_fields)

    missing = missing_fields(scenario, session.collected)
    action_hint = update_session(scenario, session, user_text, missing)

    if not api_key:
        return "请先在侧边栏配置 LLM API Key。"

    client = make_client(api_key, base_url or None)
    reply = generate_reply(
        client=client,
        model=model,
        scenario=scenario,
        session=session,
        history=history,
        user_message=user_text,
        action_hint=action_hint,
        missing=missing,
    )
    reply = post_process_reply(scenario, session, reply)

    missing = missing_fields(scenario, session.collected)
    if session.state.value == "confirm" and not session.summary_sent:
        session.summary_sent = True
        chat["summary"] = build_summary(scenario, session.collected)

    return reply


def render_chat_sidebar(scenario: Scenario, chat: dict[str, Any]) -> None:
    session: Session = chat["session"]
    st.write(f"**当前角色：** {scenario.role_name}")
    st.write(f"**岗位：** {scenario.title}")
    st.write(f"**阶段：** `{session.state.value}`")
    st.write(f"**已发报名表：** {'是' if session.form_sent else '否'}")

    if session.collected:
        st.json(session.collected)
    else:
        st.caption("暂无登记字段")

    missing = missing_fields(scenario, session.collected)
    if missing:
        st.warning(f"缺：{', '.join(missing)}")

    if chat.get("summary"):
        st.divider()
        st.header("HR 汇总预览")
        st.code(chat["summary"], language=None)

    if st.button("重置本场景对话", use_container_width=True, key=f"reset_{scenario.id}"):
        reset_scenario_chat(scenario)
        st.rerun()

    st.divider()
    st.header("岗位事实")
    st.text(format_job_facts(scenario))
