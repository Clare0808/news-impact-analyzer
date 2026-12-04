import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .models import LanguageAnalysis


DB_PATH = Path(__file__).with_name("data") / "finsight.sqlite3"


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS news_articles (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            source_code TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            published_at TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT '',
            content TEXT NOT NULL,
            analyzed_content TEXT NOT NULL,
            source_language TEXT NOT NULL,
            sentiment TEXT NOT NULL,
            confidence_json TEXT NOT NULL,
            entities_json TEXT NOT NULL,
            frequencies_json TEXT NOT NULL,
            sentences_json TEXT NOT NULL,
            translation_title TEXT NOT NULL DEFAULT '',
            translation_text TEXT NOT NULL DEFAULT '',
            analyzed_at TEXT NOT NULL
        )
    """)
    return connection


def has_article(article_id: str) -> bool:
    with closing(connect()) as connection, connection:
        return connection.execute("SELECT 1 FROM news_articles WHERE id = ?", (article_id,)).fetchone() is not None


def save_article(article: dict, analysis: LanguageAnalysis, analyzed_content: str) -> None:
    with closing(connect()) as connection, connection:
        connection.execute("""
            INSERT INTO news_articles (
                id, source, source_code, title, url, published_at, category, content,
                analyzed_content, source_language, sentiment, confidence_json, entities_json,
                frequencies_json, sentences_json, analyzed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                source = excluded.source,
                title = excluded.title,
                published_at = excluded.published_at,
                category = excluded.category,
                content = excluded.content,
                analyzed_content = excluded.analyzed_content,
                source_language = excluded.source_language,
                sentiment = excluded.sentiment,
                confidence_json = excluded.confidence_json,
                entities_json = excluded.entities_json,
                frequencies_json = excluded.frequencies_json,
                sentences_json = excluded.sentences_json,
                analyzed_at = excluded.analyzed_at
        """, (
            article["id"], article["source"], article["sourceCode"], article["title"], article["url"],
            article["publishedAt"], article.get("category", ""), article["content"], analyzed_content,
            analysis.source_language, analysis.sentiment, json.dumps(analysis.confidence),
            json.dumps([entity.model_dump() for entity in analysis.entities], ensure_ascii=False),
            json.dumps(analysis.frequencies, ensure_ascii=False),
            json.dumps([sentence.model_dump() for sentence in analysis.sentences], ensure_ascii=False),
            datetime.now(timezone.utc).isoformat(),
        ))


def _row_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"], "source": row["source"], "sourceCode": row["source_code"],
        "title": row["title"], "url": row["url"], "publishedAt": row["published_at"],
        "category": row["category"], "content": row["content"],
        "analyzedContent": row["analyzed_content"], "sourceLanguage": row["source_language"],
        "sentiment": row["sentiment"], "confidence": json.loads(row["confidence_json"]),
        "entities": json.loads(row["entities_json"]), "frequencies": json.loads(row["frequencies_json"]),
        "sentences": json.loads(row["sentences_json"]),
        "translation": {
            "title": row["translation_title"], "text": row["translation_text"]
        } if row["translation_text"] else None,
    }


def find_articles(company: str, terms: list[str], limit: int = 5) -> list[dict]:
    with closing(connect()) as connection, connection:
        rows = connection.execute(
            "SELECT * FROM news_articles ORDER BY published_at DESC LIMIT 2000"
        ).fetchall()

    company_key = company.strip().casefold()
    term_keys = list(dict.fromkeys(term.strip().casefold() for term in terms if len(term.strip()) > 1))
    ranked = []
    for row in rows:
        article = _row_dict(row)
        searchable = "\n".join((
            article["title"], article["content"], article["category"],
            " ".join(item["text"] for item in article["entities"]),
            " ".join(article["frequencies"]),
        )).casefold()
        company_hit = bool(company_key and company_key in searchable)
        hits = [term for term in term_keys if term in searchable]
        if not company_hit and not hits:
            continue
        score = (5 if company_hit else 0) + len(hits) * 2
        if company_hit and not hits:
            score += 1
        ranked.append((score, article["publishedAt"], article))

    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [article for _, _, article in ranked[:limit]]


def cache_translation(article_id: str, title: str, text: str) -> None:
    with closing(connect()) as connection, connection:
        connection.execute(
            "UPDATE news_articles SET translation_title = ?, translation_text = ? WHERE id = ?",
            (title, text, article_id),
        )


def article_count() -> int:
    with closing(connect()) as connection, connection:
        return connection.execute("SELECT COUNT(*) FROM news_articles").fetchone()[0]
