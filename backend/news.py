import csv
import hashlib
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit


DATA_DIR = Path(__file__).with_name("result")
TAIPEI = timezone(timedelta(hours=8))
SOURCE_NAMES = {"CNA": "中央社", "CTEE": "工商時報", "EDN": "經濟日報", "Wealth": "財訊"}
EMPTY_TEXT = {"延伸閱讀", "延伸閱讀：", "延伸閱讀:"}


def all_news() -> dict[str, dict]:
    files = tuple((path, path.stat().st_mtime_ns) for path in sorted(DATA_DIR.glob("*_news.csv")))
    return read_news(files)


@lru_cache(maxsize=2)
def read_news(files: tuple[tuple[Path, int], ...]) -> dict[str, dict]:
    rows = []
    for path, _ in files:
        code = path.name.removesuffix("_news.csv")
        with path.open(encoding="utf-8-sig", newline="") as file:
            for raw in csv.DictReader(file):
                text = (raw.get("Content") or "").strip()
                title = (raw.get("Header") or "").strip()
                url = (raw.get("Url") or "").strip()
                if not title or not text or text in EMPTY_TEXT or not url.startswith(("https://", "http://")):
                    continue
                try:
                    if not urlsplit(url).hostname:
                        continue
                    published = datetime.fromisoformat(raw["CreateTime"].replace("/", "-"))
                except (ValueError, KeyError, AttributeError):
                    continue
                if published.tzinfo is None:
                    published = published.replace(tzinfo=TAIPEI)
                published = published.astimezone(TAIPEI)
                article_id = f"{code.lower()}-{hashlib.sha256(url.encode()).hexdigest()[:16]}"
                rows.append((published, article_id, {
                    "id": article_id,
                    "title": title,
                    "source": SOURCE_NAMES.get(code, raw["Source"]),
                    "sourceCode": code,
                    "category": raw["Category"],
                    "subcategory": raw["SubCategory"],
                    "url": url,
                    "publishedAt": published.isoformat(),
                    "excerpt": " ".join(text.split())[:160],
                    "contentType": "excerpt" if code == "CTEE" and len(text) >= 200 else "article",
                    "content": text,
                }))

    articles = {}
    for _, article_id, article in sorted(rows, key=lambda row: row[0], reverse=True):
        articles.setdefault(article_id, article)
    return articles
