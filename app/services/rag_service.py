from __future__ import annotations

from dataclasses import dataclass, field

from app.models.schemas import RagAnalysis


POSITIVE_WORDS = {"성장", "개선", "증가", "흑자", "계약", "수주", "상향", "호조"}
NEGATIVE_WORDS = {"감소", "하락", "적자", "소송", "리콜", "악화", "부진", "하향"}


@dataclass
class TextDocument:
    title: str
    body: str
    source_link: str | None = None
    symbol: str | None = None


@dataclass
class RAGAnalyzer:
    documents: list[TextDocument] = field(default_factory=list)
    llm_enabled: bool = False

    def add_document(self, document: TextDocument) -> None:
        self.documents.append(document)

    def analyze(self, symbol: str | None = None) -> RagAnalysis:
        scoped = [doc for doc in self.documents if symbol is None or doc.symbol in {None, symbol}]
        if not scoped:
            return RagAnalysis(source="disabled", key_events=["뉴스/공시 자료가 입력되면 분석 참고 정보에 반영됩니다"])

        text = "\n".join(f"{doc.title}\n{doc.body}" for doc in scoped)
        positive_hits = sorted(word for word in POSITIVE_WORDS if word in text)
        negative_hits = sorted(word for word in NEGATIVE_WORDS if word in text)
        total = max(len(positive_hits) + len(negative_hits), 1)
        sentiment = (len(positive_hits) - len(negative_hits)) / total
        return RagAnalysis(
            sentiment_score=round(sentiment, 4),
            positive_reasons=[f"긍정 키워드: {word}" for word in positive_hits],
            negative_reasons=[f"부정 키워드: {word}" for word in negative_hits],
            key_events=[doc.title for doc in scoped[:5]],
            source_links=[doc.source_link for doc in scoped if doc.source_link],
            source="rule-based",
        )
