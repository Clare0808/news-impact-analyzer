from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


Language = Literal["en", "zh-Hans", "zh-Hant"]
SentimentLabel = Literal["positive", "neutral", "negative", "mixed"]
EntityCategory = Literal["person", "event", "time", "place", "thing"]
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class NewsInput(InputModel):
    title: str = Field(default="", max_length=300)
    text: str = Field(min_length=1, max_length=16_000)
    source_language: Literal["auto", "en", "zh-Hans", "zh-Hant"] = "auto"
    content_type: Literal["article", "excerpt"] = "article"


class SpeechInput(InputModel):
    text: str = Field(min_length=1, max_length=2_000)


class ChatHistoryTurn(InputModel):
    question: str = Field(min_length=1, max_length=2_000)
    answer: str = Field(min_length=1, max_length=5_000)


class ChatInput(InputModel):
    company: str = Field(min_length=1, max_length=120)
    question: str = Field(min_length=1, max_length=2_000)
    history: list[ChatHistoryTurn] = Field(default_factory=list, max_length=12)


class CrawlInput(InputModel):
    limit: int = Field(default=8, ge=1, le=24)


class CloudInput(InputModel):
    frequencies: dict[Term, Annotated[int, Field(strict=True, gt=0, le=16_000)]] = Field(
        min_length=1, max_length=40
    )


class Translation(BaseModel):
    title: str
    text: str


class Sentence(BaseModel):
    id: int
    text: str
    offset: int
    sentiment: SentimentLabel


class Entity(BaseModel):
    text: str
    category: EntityCategory
    source: Literal["azure_language", "agent"]


class Observation(BaseModel):
    target: str
    direction: Literal["up", "down", "mixed", "unclear"]
    status: Literal["reported", "possible"]
    sentence_id: int
    explanation: str
    watch_for: str


class CitedObservation(Observation):
    quote: str


class AgentEntity(BaseModel):
    text: str
    category: Literal["event", "thing"]


class AgentResult(BaseModel):
    summary: str
    observations: list[Observation]
    entities: list[AgentEntity]


class ChatPlan(BaseModel):
    search_terms: list[str] = Field(default_factory=list, max_length=8)
    needs_crawl: bool
    crawl_reason: str


class ChatAnswer(BaseModel):
    conclusion: str
    answer: str
    sentiment: SentimentLabel
    evidence_ids: list[str] = Field(default_factory=list, max_length=5)


class WarningMessage(BaseModel):
    feature: Literal["translation", "agent"]
    message: str


class Analysis(BaseModel):
    source_language: Language
    translation: Translation | None
    sentiment: SentimentLabel
    confidence: dict[str, float]
    sentences: list[Sentence]
    entities: list[Entity]
    frequencies: dict[str, int]
    summary: str | None
    observations: list[CitedObservation]
    warnings: list[WarningMessage]


class LanguageAnalysis(BaseModel):
    source_language: Language
    sentiment: SentimentLabel
    confidence: dict[str, float]
    sentences: list[Sentence]
    entities: list[Entity]
    frequencies: dict[str, int]
