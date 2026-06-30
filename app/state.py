"""会话状态机。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from app.scenario import Scenario


class ChatState(str, Enum):
    CONSULT = "consult"
    PRESCREEN = "prescreen"
    COLLECT = "collect"
    CONFIRM = "confirm"
    HUMAN = "human"


INTERVIEW_KEYWORDS = (
    "面试", "过去", "来", "明天", "今天", "报名", "怎么填", "发我表", "发表", "登记表",
    "去公司", "看看", "到公司", "约个", "上午", "下午",
)
INTERVIEW_EXPLICIT_KEYWORDS = (
    "约面试", "去面试", "去公司", "到公司", "来公司", "可以去", "想去", "过去看看",
    "什么时候面试", "明天去", "后天去", "面试吗", "去聊聊", "来看看",
)
ACCEPT_JOB_KEYWORDS = (
    "能接受", "可以接受", "可以做", "能胜任", "有兴趣", "感兴趣", "想干", "想做",
    "没问题", "愿意", "考虑", "岗位可以",
)
CONTACT_REQUEST_KEYWORDS = (
    "微信", "联系方式", "怎么加", "加你", "加我", "电话", "vx", "VX",
)
OBJECTION_KEYWORDS = (
    "骗", "坑", "不靠谱", "负面", "视频", "担心", "害怕", "不敢", "不信",
)
AGREE_KEYWORDS = (
    "符合", "没问题", "可以", "好的", "行", "嗯", "发吧", "你问吧", "问吧",
)
HUMAN_KEYWORDS = ("人工", "真人", "转人工", "找老板", "找负责人")


@dataclass
class Session:
    state: ChatState = ChatState.CONSULT
    collected: dict[str, str] = field(default_factory=dict)
    form_sent: bool = False
    summary_sent: bool = False
    turn_count: int = 0

    def reset(self) -> None:
        self.state = ChatState.CONSULT
        self.collected = {}
        self.form_sent = False
        self.summary_sent = False
        self.turn_count = 0


def is_passive(scenario: Scenario) -> bool:
    return scenario.meta.get("engagement_mode") == "passive"


def detect_signals(text: str) -> set[str]:
    text = text.strip().lower()
    signals: set[str] = set()
    if any(k in text for k in INTERVIEW_KEYWORDS):
        signals.add("wants_interview")
    if any(k in text for k in INTERVIEW_EXPLICIT_KEYWORDS):
        signals.add("wants_interview_explicit")
    if any(k in text for k in ACCEPT_JOB_KEYWORDS):
        signals.add("accepts_job")
    if any(k in text for k in CONTACT_REQUEST_KEYWORDS):
        signals.add("asks_contact")
    if any(k in text for k in OBJECTION_KEYWORDS):
        signals.add("objection")
    if any(k in text for k in AGREE_KEYWORDS):
        signals.add("agree")
    if any(k in text for k in HUMAN_KEYWORDS):
        signals.add("human")
    if "?" in text or "？" in text or any(
        k in text for k in ("多少", "怎么", "啥", "吗", "么", "几", "哪", "是否", "包吃", "包住", "工资", "薪资", "工时")
    ):
        signals.add("question")
    return signals


def ready_to_advance(scenario: Scenario, signals: set[str]) -> bool:
    """是否满足从咨询推进到约面试/换微信的条件。"""
    if is_passive(scenario):
        return bool(
            signals & {"wants_interview_explicit", "asks_contact"}
            or (signals & {"accepts_job"} and not signals & {"question"})
            or (signals & {"wants_interview"} and signals & {"accepts_job"})
        )
    return bool(
        signals & {"wants_interview", "wants_interview_explicit", "asks_contact"}
        or ("agree" in signals)
    )


def update_session(scenario: Scenario, session: Session, user_text: str, missing_field_labels: list[str]) -> str:
    """根据用户输入更新状态，返回给 LLM 的行动提示。"""
    session.turn_count += 1
    signals = detect_signals(user_text)
    hints = scenario.meta.get("flow_hints", {})
    passive = is_passive(scenario)

    if "human" in signals:
        session.state = ChatState.HUMAN
        return "用户要求人工接待，礼貌说明已记录并会尽快由同事跟进。"

    if session.state == ChatState.CONSULT:
        if ready_to_advance(scenario, signals):
            session.state = ChatState.PRESCREEN
            return hints.get(
                "prescreen",
                "用户已明确意向。确认方便时间，说明加微信、到了联系即可，保持简短。",
            )
        if "objection" in signals:
            return hints.get(
                "objection",
                "用户有顾虑。只针对顾虑作答，不要借机邀约面试或索要微信。",
            )
        if passive:
            return hints.get(
                "consult",
                "只回答用户当前问题，答完即停。不要追问还有什么想了解，不要主动邀约面试或索要微信。",
            )
        return "正常咨询。根据岗位事实回答问题，回复简短自然。"

    if session.state == ChatState.PRESCREEN:
        if "question" in signals and not signals & {"wants_interview_explicit", "asks_contact"}:
            session.state = ChatState.CONSULT
            return hints.get(
                "consult",
                "用户还在咨询细节。只回答当前问题，不要主动邀约或索要微信。",
            )
        if ready_to_advance(scenario, signals) or "agree" in signals:
            session.state = ChatState.COLLECT
            return hints.get(
                "collect",
                "确认面试时间和微信联系方式，提醒到了联系，保持简短。",
            )
        return hints.get(
            "prescreen",
            "确认对方方便的时间，说明加微信、到了联系。",
        )

    if session.state == ChatState.COLLECT:
        if not missing_field_labels:
            session.state = ChatState.CONFIRM
            return hints.get("confirm", "简短确认面试安排即可。")
        if not session.form_sent:
            return hints.get("collect", "确认面试时间和联系方式，不要客套推销。")
        return (
            f"用户正在补充信息，仍缺：{', '.join(missing_field_labels)}。"
            "简短指出缺项即可。"
        )

    if session.state == ChatState.CONFIRM:
        if passive and "question" in signals:
            session.state = ChatState.CONSULT
            return hints.get("consult", "只回答当前问题，不要重复推销面试。")
        return hints.get("confirm", "若用户还有问题则简短回答，否则简短收尾。")

    return f"保持{scenario.role_name}语气，简短自然回复。"
