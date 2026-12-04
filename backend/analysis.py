import asyncio
import re
from collections import Counter
from typing import cast

from nltk.stem import PorterStemmer
from wordcloud import STOPWORDS

from .azure_services import AzureError, AzureServices
from .models import (
    Analysis, CitedObservation, Entity, EntityCategory, Language, LanguageAnalysis, NewsInput,
    Sentence, Translation, WarningMessage,
)


ENTITY_CATEGORIES: dict[str, EntityCategory] = {
    "Person": "person",
    "Event": "event",
    "DateTime": "time",
    "Date": "time",
    "Time": "time",
    "DateRange": "time",
    "TimeRange": "time",
    "Location": "place",
    "GPE": "place",
    "Address": "place",
    "Organization": "thing",
    "Product": "thing",
}
LANGUAGE_CODES = {
    "en": "en", "zh": "zh-Hans", "zh_chs": "zh-Hans", "zh_cht": "zh-Hant",
    "zh-hans": "zh-Hans", "zh-hant": "zh-Hant",
}
BREAKS = re.compile(r"[。！？!?\n]+|\.(?=\s)|\s+")
ENGLISH_WORD = re.compile(r"[a-zA-Z0-9]+")
STEMMER = PorterStemmer()


def split_article(text: str) -> list[tuple[int, str]]:
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + 4000, len(text))
        if end < len(text):
            boundaries = list(BREAKS.finditer(text, start + 3400, end))
            sentence_breaks = [match for match in boundaries if match.group()[0] in "。！？!?\n."]
            candidates = sentence_breaks or boundaries
            if candidates:
                end = candidates[-1].end()
        chunk = text[start:end]
        if chunk.strip():
            chunks.append((start, chunk))
        start = end
    return chunks


async def get_language(services: AzureServices, article: NewsInput) -> Language:
    if article.source_language != "auto":
        return article.source_language
    [document] = await services.language("LanguageDetection", [{"id": "1", "text": article.text[:2000]}])
    detection = document.get("detectedLanguage", {})
    code = detection.get("iso6391Name", "").lower()
    if code == "zh" and detection.get("scriptIso15924Code") == "Hant":
        return "zh-Hant"
    if code not in LANGUAGE_CODES:
        raise AzureError("目前支援英文與中文新聞，請檢查來源語言。", status=422)
    return cast(Language, LANGUAGE_CODES[code])


def english_terms(text: str) -> list[str]:
    return [STEMMER.stem(word.lower()) for word in ENGLISH_WORD.findall(text)]


def key_phrase_counts(phrase_documents: list[dict], text: str, language: Language) -> dict[str, int]:
    counts = Counter()
    seen = set()
    terms = english_terms(text) if language == "en" else []
    for document in phrase_documents:
        for phrase in document["keyPhrases"]:
            phrase = phrase.strip()
            folded = phrase.casefold()
            if not 1 <= len(phrase) <= 60 or folded in seen:
                continue
            seen.add(folded)
            if language == "en":
                words = english_terms(phrase)
                if not words or all(word.lower() in STOPWORDS for word in ENGLISH_WORD.findall(phrase)):
                    continue
                count = sum(terms[i:i + len(words)] == words for i in range(len(terms) - len(words) + 1))
            else:
                count = sum(1 for _ in re.finditer(re.escape(phrase), text, re.IGNORECASE))
            if count:
                counts[phrase] = count
    return dict(counts.most_common(40))


async def analyze_news(services: AzureServices, article: NewsInput) -> Analysis:
    base = await analyze_language_news(services, article)
    language = base.source_language
    sentences = base.sentences
    entities = {(entity.category, entity.text.casefold()): entity for entity in base.entities}
    frequencies = base.frequencies

    async def translation() -> Translation | None:
        if language == "zh-Hant":
            return None
        return await services.translate(article.title, article.text, language)

    translated, integrated = await asyncio.gather(
        translation(),
        services.integrate({
            "title": article.title,
            "content_type": article.content_type,
            "sentiment": base.sentiment,
            "entities": [item.model_dump() for item in list(entities.values())[:60]],
            "keywords": list(frequencies),
            "sentences": [{"id": row.id, "text": row.text} for row in sentences],
        }),
        return_exceptions=True,
    )
    warnings = []
    if isinstance(translated, AzureError):
        warnings.append(WarningMessage(feature="translation", message=str(translated)))
        translated = None
    elif isinstance(translated, BaseException):
        raise translated

    observations = []
    summary = None
    if isinstance(integrated, AzureError):
        warnings.append(WarningMessage(feature="agent", message=str(integrated)))
    elif isinstance(integrated, BaseException):
        raise integrated
    else:
        summary = integrated.summary.strip() or None
        quotes = {sentence.id: sentence.text for sentence in sentences}
        source_text = f"{article.title}\n{article.text}".casefold()
        for observation in integrated.observations[:3]:
            target = observation.target.strip()
            quote = quotes.get(observation.sentence_id)
            if target and target.casefold() in source_text and quote:
                observations.append(CitedObservation(**observation.model_dump(), quote=quote))
        for entity in integrated.entities[:5]:
            text = entity.text.strip()
            key = (entity.category, text.casefold())
            if text and text.casefold() in source_text and key not in entities:
                entities[key] = Entity(text=text, category=entity.category, source="agent")

    return Analysis(
        source_language=language, translation=translated, sentiment=base.sentiment, confidence=base.confidence,
        sentences=sentences, entities=list(entities.values()), frequencies=frequencies,
        summary=summary, observations=observations, warnings=warnings,
    )


async def analyze_language_news(services: AzureServices, article: NewsInput) -> LanguageAnalysis:
    """Run and return the Azure Language stage without translation or generative analysis."""
    language = await get_language(services, article)
    chunks = split_article(article.text)
    documents = [
        {"id": str(index), "language": language, "text": chunk}
        for index, (_, chunk) in enumerate(chunks)
    ]
    sentiment_docs, entity_docs, phrase_docs = await asyncio.gather(
        services.language("SentimentAnalysis", documents, stringIndexType="UnicodeCodePoint"),
        services.language("EntityRecognition", documents, stringIndexType="UnicodeCodePoint"),
        services.language("KeyPhraseExtraction", documents),
    )

    sentences = []
    scores: Counter[str] = Counter()
    labels = set()
    for (start, chunk), document in zip(chunks, sentiment_docs, strict=True):
        labels.add(document["sentiment"])
        for label, score in document["confidenceScores"].items():
            scores[label] += score * len(chunk)
        for sentence in document["sentences"]:
            quote = sentence["text"]
            offset = sentence["offset"]
            if quote and chunk[offset:offset + len(quote)] == quote:
                sentences.append(Sentence(
                    id=len(sentences) + 1, text=quote, offset=start + offset, sentiment=sentence["sentiment"]
                ))

    sentiment = next(iter(labels)) if len(labels) == 1 else max(scores, key=scores.__getitem__)
    if "mixed" in labels or {"positive", "negative"} <= labels:
        sentiment = "mixed"
    confidence = {label: round(score / sum(len(chunk) for _, chunk in chunks), 4) for label, score in scores.items()}

    entities = {}
    for document in entity_docs:
        for entity in document["entities"]:
            category = ENTITY_CATEGORIES.get(entity["category"])
            if category:
                text = entity["text"]
                entities[category, text.casefold()] = Entity(text=text, category=category, source="azure_language")

    return LanguageAnalysis(
        source_language=language,
        sentiment=sentiment,
        confidence=confidence,
        sentences=sentences,
        entities=list(entities.values()),
        frequencies=key_phrase_counts(phrase_docs, article.text, language),
    )
