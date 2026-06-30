"""查看与管理已有业务场景（导入请在 Cursor Agent 中完成）。"""

from __future__ import annotations

import streamlit as st
import yaml

from app.config_builder.validate import validate_all, validate_scenario
from app.scenario import list_scenarios, load_scenario, scenario_label

st.set_page_config(page_title="场景管理", page_icon="📁", layout="wide")

st.title("场景管理")
st.info(
    "**场景导入请在 Cursor Agent 里完成**：简单描述岗位背景，附上聊天记录图片或文本，"
    "让 Agent 生成 `data/scenarios/{id}/` 下的配置文件。"
    "本页仅用于查看与校验已有场景，无需配置 API Key。"
)

with st.expander("在 Cursor 里怎么说（示例）", expanded=False):
    st.markdown("""
```
请根据附件聊天记录，为「地铁安检」岗位创建场景配置，场景 ID 用 subway_security。
求职者已在招聘网站看过信息。参考 data/scenarios/subway_security 的格式。
```

Agent 会读取图片、写入五个配置文件，并运行 `python -m app.config_builder validate`。
规范见 `app/config_builder/prompts.py` 与 `.cursor/rules/scenario-import.mdc`。
    """)

if st.button("🔍 校验全部场景", use_container_width=True):
    results = validate_all()
    for sid, errs in results.items():
        if errs:
            st.error(f"**{sid}**：" + "；".join(errs))
        else:
            st.success(f"**{sid}**：校验通过")

st.divider()
st.subheader("已有场景")

scenarios = list_scenarios()
if not scenarios:
    st.caption("暂无场景。请在 Cursor Agent 中导入第一个场景。")
else:
    for sid in scenarios:
        label = scenario_label(sid)
        errs = validate_scenario(sid)
        status = "✅" if not errs else "⚠️"
        with st.expander(f"{status} {label} · `{sid}`"):
            if errs:
                st.warning("校验问题：" + "；".join(errs))
            try:
                sc = load_scenario(sid)
                c1, c2, c3 = st.columns(3)
                c1.metric("登记字段", len(sc.form_fields))
                c2.metric("参考对话", len(sc.few_shots))
                c3.metric("角色", sc.role_name)

                tab_meta, tab_job, tab_form, tab_few, tab_tpl = st.tabs(
                    ["meta", "job", "字段", "few-shot", "报名表"]
                )
                with tab_meta:
                    st.code(
                        yaml.dump(
                            {k: v for k, v in sc.meta.items() if k != "id"},
                            allow_unicode=True,
                            sort_keys=False,
                        ),
                        language="yaml",
                    )
                with tab_job:
                    st.json(sc.job)
                with tab_form:
                    st.json(sc.form_fields)
                with tab_few:
                    st.json(sc.few_shots)
                with tab_tpl:
                    st.text(sc.registration_template)
            except Exception as exc:
                st.error(str(exc))
