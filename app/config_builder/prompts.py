"""
场景配置编写规范（供 Cursor Agent 阅读）。

用户在 IDE 里描述岗位背景并附上聊天记录图片/文本时，
由 Agent 直接阅读材料并写入 data/scenarios/{id}/，不经过 Streamlit 或第三方 API。
"""

from __future__ import annotations

# Agent 生成场景时必须产出的文件
SCENARIO_FILES = (
    "meta.yaml",
    "job.json",
    "form_fields.yaml",
    "few_shot.json",
    "registration_template.txt",
)

AGENT_WORKFLOW = """
## Cursor Agent 场景导入流程

1. 用户说明：岗位背景、场景 ID（英文 snake_case）、聊天记录位置（图片或文本）
2. 阅读聊天记录与岗位说明，理解对话流程与语气
3. 在 data/scenarios/{id}/ 下创建五个文件（结构见下方）
4. 运行校验：python -m app.config_builder validate {id}
5. 告知用户到 Streamlit「聊天测试」页切换该场景验证

## 原则
- 岗位事实只写对话/用户说明里出现的内容，不编造薪资工时
- few_shot 是语气与思路参考，不是让机器人照抄的固定回复
- registration_template 与真实聊天中顾问发出的表格格式一致
- meta.greeting 是求职者加微信后的第一条欢迎风格（可略归纳，保持口语）
"""

META_SCHEMA = """
meta.yaml 字段：
  title: 岗位名称
  role_name: 招聘顾问（或用户指定角色名）
  background: 对话背景（如：已在招聘网站看过信息并留微信）
  greeting: 开场白（多行用 |）
  registration_title: 报名表标题
  answer_scope: 可回答话题列表
  style_notes: 语气风格要点列表
  flow_hints:
    prescreen: 预审注意事项
    objection: 化解顾虑方式
    collect: 收集报名信息注意事项
"""

JOB_SCHEMA = """
job.json：结构化岗位事实；建议同时填写 facts_text（多行中文摘要，供 LLM 直接引用）
  job_id, title, salary, shift, benefits, pay_rule, min_duration,
  requirements, work_desc, location, tips, facts_text(optional)
"""

FORM_SCHEMA = """
form_fields.yaml：
  fields:
    - key: name          # 英文 snake_case
      label: 姓名
      required: true
"""

FEW_SHOT_SCHEMA = """
few_shot.json：数组，每项 { note, user, assistant }
  - note 说明这条参考解决什么问题（如：化解被骗顾虑）
  - user/assistant 归纳自真实聊天，保留口语感
"""

TEMPLATE_SCHEMA = """
registration_template.txt：纯文本，首行为标题，后续每行「字段名:」
"""

EXTRACTION_SCHEMA_HINT = f"""
{AGENT_WORKFLOW}
{META_SCHEMA}
{JOB_SCHEMA}
{FORM_SCHEMA}
{FEW_SHOT_SCHEMA}
{TEMPLATE_SCHEMA}
"""

# 以下供可选的 LLM 脚本分析使用（非主流程）
EXTRACTION_SYSTEM = """你是招聘对话分析专家。根据聊天记录提炼场景配置。
只输出合法 JSON，结构同 AGENT_WORKFLOW 中的说明。不要编造对话里没有的岗位事实。"""


def build_text_extraction_prompt(chat_text: str, scenario_hint: str = "") -> str:
    hint = f"\n用户补充说明：{scenario_hint}\n" if scenario_hint else ""
    return f"{EXTRACTION_SCHEMA_HINT}\n{hint}\n--- 聊天记录文本 ---\n{chat_text}\n"


def build_image_extraction_prompt(scenario_hint: str = "") -> str:
    hint = f"\n用户补充说明：{scenario_hint}\n" if scenario_hint else ""
    return f"""{EXTRACTION_SCHEMA_HINT}
{hint}
请阅读聊天截图（绿色气泡一般为招聘方），理解流程后按上述结构输出 JSON。
"""
