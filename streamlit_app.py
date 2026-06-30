"""招聘顾问 Agent - 首页"""

import streamlit as st

st.set_page_config(page_title="招聘顾问 Agent", page_icon="💼", layout="wide")

st.title("招聘顾问 Agent")
st.markdown("""
### 功能导航

1. **💬 聊天测试** — 切换业务场景，模拟求职者对话（使用 `.env` 中的第三方 LLM API）
2. **📁 场景管理** — 查看与校验已有场景配置

### 场景导入（在 Cursor Agent 中完成）

不在网页里配置 API。在 Cursor 对话中说明岗位背景并附上聊天记录，Agent 会：
- 阅读聊天图片/文本
- 生成 `data/scenarios/{场景ID}/` 五个配置文件
- 运行 `python -m app.config_builder validate {id}`

示例提示词见「场景管理」页。

### 场景目录结构

```
data/scenarios/{场景ID}/
├── meta.yaml
├── job.json
├── form_fields.yaml
├── few_shot.json
└── registration_template.txt
```
""")

from app.scenario import list_scenarios, scenario_label

scenarios = list_scenarios()
if scenarios:
    st.subheader("已有场景")
    for sid in scenarios:
        st.write(f"- **{scenario_label(sid)}** · `{sid}`")
else:
    st.info("暂无场景。在 Cursor Agent 中描述岗位并附上聊天记录即可创建第一个场景。")
