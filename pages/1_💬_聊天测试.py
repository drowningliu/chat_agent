"""按业务场景测试聊天效果。"""

import streamlit as st

from app.scenario import load_scenario
from app.ui.common import (
    get_scenario_chat,
    process_user_message,
    render_chat_sidebar,
    render_llm_config,
    render_scenario_selector,
)

st.set_page_config(page_title="聊天测试", page_icon="💬", layout="wide")

st.title("聊天测试")
st.caption("切换不同业务场景即可更换聊天角色；参考对话仅供 LLM 学习语气，回复会结合上下文重新生成。")

with st.sidebar:
    st.header("LLM 配置")
    api_key, base_url, model = render_llm_config()
    st.divider()
    scenario_id = render_scenario_selector()
    scenario = load_scenario(scenario_id)
    st.divider()
    chat = get_scenario_chat(scenario)
    render_chat_sidebar(scenario, chat)

for msg in chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input(f"模拟求职者（{scenario.title}）…"):
    chat["messages"].append({"role": "user", "content": prompt})
    with st.spinner("思考中…"):
        try:
            reply = process_user_message(scenario, chat, prompt, api_key, base_url, model)
        except Exception as exc:
            reply = f"调用 LLM 失败：{exc}"
    chat["messages"].append({"role": "assistant", "content": reply})
    st.rerun()
