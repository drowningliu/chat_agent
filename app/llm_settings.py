"""LLM 配置：Streamlit Secrets 优先，本机 .env 兜底。"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

_DEFAULT_BASE_URL = "https://api.openai.com/v1"
_DEFAULT_MODEL = "gpt-4o-mini"
_SECRET_KEYS = ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL")


def _from_secrets(key: str) -> str | None:
    try:
        if key in st.secrets:
            val = st.secrets[key]
            if val is not None and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    try:
        llm = st.secrets.get("llm", {})
        if key in llm and str(llm[key]).strip():
            return str(llm[key]).strip()
    except Exception:
        pass
    return None


def get_config_value(key: str, default: str = "") -> str:
    """读取配置：Secrets 优先，其次环境变量 / .env。"""
    secret = _from_secrets(key)
    if secret:
        return secret
    return (os.getenv(key) or default).strip()


def get_llm_config() -> tuple[str, str, str]:
    api_key = get_config_value("OPENAI_API_KEY")
    base_url = get_config_value("OPENAI_BASE_URL", _DEFAULT_BASE_URL)
    model = get_config_value("OPENAI_MODEL", _DEFAULT_MODEL)
    return api_key, base_url, model


def llm_is_configured() -> bool:
    return bool(get_config_value("OPENAI_API_KEY"))
