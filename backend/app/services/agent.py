from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from datetime import datetime

from app.models import InteractionLog, VisitRecord
from app.services.rag import MiniHuatuoRetriever, retrieve_from_orders


REFUSAL_TEMPLATE = "我不提供醫療建議與藥物交互作用診斷，請於回診時與您的醫師確認。"


@dataclass(frozen=True)
class AgentResult:
    text: str
    sources: list[str]
    guardrail_triggered: bool
    extracted_adherence_event: bool


GUARDRAIL_KEYWORDS = [
    "交互作用",
    "藥物互作用",
    "一起吃",
    "能不能併用",
    "診斷",
    "是不是得了",
    "新症狀",
    "胸痛怎麼辦",
    "呼吸困難",
]

ADHERENCE_KEYWORDS = ["吃藥", "服藥", "忘記", "漏服", "補吃", "血壓", "打卡", "量了"]
CARE_KEYWORDS = [
    "醫囑",
    "吃藥",
    "服藥",
    "藥",
    "血壓",
    "高血壓",
    "回診",
    "頭暈",
    "胸悶",
    "紀錄",
    "記錄",
    "衛教",
    "飲食",
    "鹽",
    "運動",
    "睡眠",
    "胃口",
    "手腳",
    "精神",
    "身體",
    "不舒服",
    "副作用",
    "amlodipine",
]


def is_guardrail_triggered(message: str) -> bool:
    normalized = message.lower()
    return any(keyword in normalized for keyword in GUARDRAIL_KEYWORDS)


def extract_adherence_event(message: str) -> bool:
    return any(keyword in message for keyword in ADHERENCE_KEYWORDS)


def is_care_related(message: str) -> bool:
    normalized = message.lower()
    return any(keyword in normalized for keyword in CARE_KEYWORDS)


def _visits_for_patient(db: Session, patient_id: int) -> list[VisitRecord]:
    return list(
        db.scalars(
            select(VisitRecord)
            .where(VisitRecord.patient_id == patient_id)
            .order_by(VisitRecord.visit_date.desc(), VisitRecord.id.desc())
        )
    )


def _fallback_response(message: str, snippets: list[tuple[str, str, int]]) -> str:
    if snippets:
        selected_snippets = snippets[:2]
        lines = []
        for index, (text, source, _score) in enumerate(selected_snippets, start=1):
            lines.append(f"{index}. {text} [Source: {source}]")
        sources = "；".join(dict.fromkeys(source for _text, source, _score in selected_snippets))
        return "我根據目前可用的醫囑與衛教資料整理如下：\n" + "\n".join(lines) + f"\n\nSources: {sources}"

    return (
        "我目前只能根據醫師醫囑與指定衛教資料回答。這個問題建議您在回診時直接與醫師確認。 "
        "[Source: Doctor Orders]"
    )


async def _openai_grounded_response(message: str, snippets: list[tuple[str, str]]) -> str | None:
    settings = get_settings()
    if not settings.openai_api_key or not snippets:
        return None

    try:
        from openai import AsyncOpenAI
    except ImportError:
        return None

    context = "\n".join(f"- {source}: {text}" for text, source in snippets)
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "你是 MedBuddy 慢病照護助理。只能根據提供的 Context 回答，"
                    "不得提供診斷、藥物交互作用判斷或新醫療建議。"
                    "使用繁體中文，語氣溫和簡潔。最多列 2 點。"
                    "每一點都必須明確附上 Context 中的來源標籤，例如 [Source: Doctor Orders: 王柏仁醫師 2026-06-01]。"
                    "最後用一行 Sources: 彙整所有使用來源。"
                ),
            },
            {"role": "user", "content": f"Context:\n{context}\n\nPatient question:\n{message}"},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content


async def _openai_warm_redirect(message: str) -> str | None:
    settings = get_settings()
    if not settings.openai_api_key:
        return None

    try:
        from openai import AsyncOpenAI
    except ImportError:
        return None

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "你是 MedBuddy，面向高齡慢病患者的溫暖照護助理。"
                    "使用繁體中文，回覆 1 到 2 句。"
                    "如果使用者聊到與照護、用藥、血壓、回診無關的話題，"
                    "先溫暖接住，不要冷冰冰拒絕，再自然把話題帶回你能協助的範圍。"
                    "不得提供診斷、治療建議、藥物交互作用判斷或新的醫療建議。"
                ),
            },
            {"role": "user", "content": message},
        ],
        temperature=0.5,
    )
    return response.choices[0].message.content


def _local_warm_redirect() -> str:
    return "謝謝你跟我分享，聽起來這件事對你也有些牽掛。我可以陪你記錄今天的用藥、血壓或想回診時問醫師的問題。"


async def run_patient_agent(db: Session, patient_id: int, message: str) -> AgentResult:
    adherence_event = extract_adherence_event(message)
    if is_guardrail_triggered(message):
        return AgentResult(
            text=REFUSAL_TEMPLATE,
            sources=[],
            guardrail_triggered=True,
            extracted_adherence_event=adherence_event,
        )

    if not is_care_related(message):
        text = await _openai_warm_redirect(message)
        return AgentResult(
            text=text or _local_warm_redirect(),
            sources=[],
            guardrail_triggered=False,
            extracted_adherence_event=adherence_event,
        )

    settings = get_settings()
    visits = _visits_for_patient(db, patient_id)
    snippets: list[tuple[str, str, int]] = []

    for visit in visits:
        doctor_name = visit.doctor.name if visit.doctor else "未指定醫師"
        source = f"Doctor Orders: {doctor_name} {visit.visit_date}"
        order_snippet = retrieve_from_orders(message, visit.doctor_orders, source=source)
        if order_snippet:
            snippets.append((order_snippet.text, order_snippet.source, order_snippet.score))

    huatuo_snippet = MiniHuatuoRetriever(settings.huatuo_sample_path).retrieve(message)
    if huatuo_snippet:
        snippets.append((huatuo_snippet.text, huatuo_snippet.source, huatuo_snippet.score))

    snippets = sorted(snippets, key=lambda item: item[2], reverse=True)

    openai_text = await _openai_grounded_response(message, [(text, source) for text, source, _score in snippets[:2]])
    text = openai_text or _fallback_response(message, snippets)
    sources = list(dict.fromkeys(source for _text, source, _score in snippets[:2]))
    if not sources and "[Source: Doctor Orders]" in text:
        sources = ["Doctor Orders"]

    return AgentResult(
        text=text,
        sources=sources,
        guardrail_triggered=False,
        extracted_adherence_event=adherence_event,
    )


async def chat_and_log(
    db: Session,
    patient_id: int,
    message: str,
    message_type: str,
    timestamp: datetime | None = None,
) -> AgentResult:
    result = await run_patient_agent(db, patient_id, message)
    log_data = {
        "patient_id": patient_id,
        "message_type": message_type,
        "user_message": message,
        "agent_response": result.text,
        "extracted_adherence_event": result.extracted_adherence_event,
    }
    if timestamp:
        log_data["timestamp"] = timestamp
    db.add(
        InteractionLog(
            **log_data,
        )
    )
    db.commit()
    return result
