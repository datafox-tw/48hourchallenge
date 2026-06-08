import json
from dataclasses import dataclass
from pathlib import Path


HUATUO_SOURCE = "FreedomIntelligence/huatuo_encyclopedia_qa"
ORDERS_SOURCE = "Doctor Orders"


@dataclass(frozen=True)
class GroundedSnippet:
    text: str
    source: str
    score: int = 0


def _score(query: str, candidate: str) -> int:
    normalized_query = query.lower()
    normalized_candidate = candidate.lower()
    phrase_score = 0
    keyword_groups = [
        ["血壓", "高血壓", "量血壓", "居家血壓"],
        ["吃藥", "服藥", "藥", "amlodipine", "漏服", "忘記"],
        ["回診", "醫師", "醫囑", "診所"],
        ["頭暈", "胸悶", "不舒服", "異常"],
        ["飲食", "鹽", "運動", "睡眠"],
        ["胃口", "手腳", "精神", "體感", "中醫"],
        ["紀錄", "記錄", "量測"],
    ]
    for group in keyword_groups:
        query_hit = any(keyword.lower() in normalized_query for keyword in group)
        candidate_hit = any(keyword.lower() in normalized_candidate for keyword in group)
        if query_hit and candidate_hit:
            phrase_score += 5
    char_score = sum(1 for char in set(query) if char.strip() and char in candidate)
    return phrase_score + char_score


class MiniHuatuoRetriever:
    def __init__(self, sample_path: Path):
        self.sample_path = sample_path
        self._items: list[dict[str, str]] | None = None

    def _load(self) -> list[dict[str, str]]:
        if self._items is None:
            with self.sample_path.open(encoding="utf-8") as file:
                self._items = json.load(file)
        return self._items

    def retrieve(self, query: str) -> GroundedSnippet | None:
        best_item: dict[str, str] | None = None
        best_score = 0
        for item in self._load():
            text = f"{item['question']} {item['answer']}"
            score = _score(query, text)
            if score > best_score:
                best_item = item
                best_score = score

        if not best_item or best_score < 2:
            return None
        return GroundedSnippet(text=best_item["answer"], source=HUATUO_SOURCE, score=best_score)


def retrieve_from_orders(query: str, doctor_orders: str, source: str = ORDERS_SOURCE) -> GroundedSnippet | None:
    if not doctor_orders:
        return None

    score = _score(query, doctor_orders)
    if score >= 5:
        return GroundedSnippet(text=doctor_orders, source=source, score=score)
    return None
