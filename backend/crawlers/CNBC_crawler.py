import argparse
import csv
import json
import re
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


API_URL = "https://webql-redesign.cnbcfm.com/graphql"
SECTION_ID = "19854910"
QUERY_HASH = "43ed5bcff58371b2637d1f860e593e2b56295195169a5e46209ba0abb85288b7"
FIELDS = ("Source", "Category", "SubCategory", "Url", "Header", "CreateTime", "Content")
OUTPUT = Path(__file__).resolve().parents[1] / "result" / "CNBC_news.csv"
STATE_MARKER = re.compile(r"window\.__s_data\s*=")


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "FinSightCourseCrawler/1.0"})
    with urlopen(request, timeout=20) as response:
        return response.read()


def get_news_data(offset: int) -> dict:
    query = urlencode({
        "operationName": "getAssetList",
        "variables": json.dumps({
            "id": SECTION_ID, "offset": offset, "pageSize": 24,
            "nonFilter": True, "includeNative": False, "include": [],
        }),
        "extensions": json.dumps({"persistedQuery": {"version": 1, "sha256Hash": QUERY_HASH}}),
    })
    payload = json.loads(fetch(f"{API_URL}?{query}"))
    data = payload.get("data") or {}
    asset_list = data.get("assetList")
    if not isinstance(asset_list, dict) or not isinstance(asset_list.get("assets"), list):
        raise ValueError("CNBC did not return a usable article list.")
    return asset_list


def find_article_body(value: object) -> str:
    if isinstance(value, dict):
        data = value.get("data")
        if value.get("name") == "articleBody" and isinstance(data, dict):
            body = data.get("articleBodyText")
            if isinstance(body, str) and body.strip():
                return body.strip()
        items = value.values()
    elif isinstance(value, list):
        items = value
    else:
        return ""
    for item in items:
        if body := find_article_body(item):
            return body
    return ""


def parse_article(html: bytes) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script", string=STATE_MARKER):
        source = str(script.string)
        start = source.find("{", STATE_MARKER.search(source).end())
        if start == -1:
            continue
        try:
            data, _ = json.JSONDecoder().raw_decode(source, start)
        except json.JSONDecodeError:
            continue
        if body := find_article_body(data):
            return body
    return ""


def crawl(pages: int, limit: int | None, offset: int) -> list[dict]:
    rows = []
    seen_urls = set()
    for _ in range(pages):
        page = get_news_data(offset)
        assets = page["assets"]
        if not assets:
            break
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            url = asset.get("url") or ""
            title = asset.get("title")
            published = asset.get("datePublished")
            parts = urlsplit(url)
            if not title or not published or url in seen_urls:
                continue
            if parts.scheme != "https" or parts.netloc not in {"www.cnbc.com", "cnbc.com"}:
                continue
            seen_urls.add(url)
            time.sleep(1)
            try:
                body = parse_article(fetch(url))
            except HTTPError as error:
                if error.code in (404, 410):
                    continue
                raise
            if not body:
                continue
            rows.append({
                "Source": "CNBC", "Category": page.get("sectionLabel") or "Tech", "SubCategory": "",
                "Url": url, "Header": title, "CreateTime": published, "Content": body,
            })
            if limit is not None and len(rows) == limit:
                return rows
        step = (page.get("pagination") or {}).get("pageSize")
        offset += step if isinstance(step, int) and step > 0 else len(assets)
        time.sleep(1)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", newline="", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ask the running FinSight backend to fetch, analyze and save recent CNBC news."
    )
    parser.add_argument("--limit", type=int, default=8, help="Maximum number of new articles to analyze (1–24).")
    parser.add_argument("--api", default="http://127.0.0.1:8000/api/news/refresh", help="Backend refresh endpoint.")
    args = parser.parse_args()
    if not 1 <= args.limit <= 24:
        parser.error("Limit must be between 1 and 24.")
    request = Request(
        args.api,
        data=json.dumps({"limit": args.limit}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=600) as response:
            result = json.loads(response.read())
    except HTTPError as error:
        parser.exit(1, f"FinSight refresh failed (HTTP {error.code}).\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not reach the FinSight backend: {error}\n")
    print(f"Analyzed and saved {result.get('analyzed', 0)} CNBC articles to the FinSight database.")


if __name__ == "__main__":
    main()
