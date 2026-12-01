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
    parser = argparse.ArgumentParser(description="Collect CNBC technology news into the FinSight CSV format.")
    parser.add_argument("--pages", type=int, default=10, help="Maximum number of listing pages to fetch.")
    parser.add_argument("--limit", type=int, help="Stop after this many articles with a body.")
    parser.add_argument("--offset", type=int, default=0, help="Start at this listing offset.")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="CSV output path.")
    args = parser.parse_args()
    if args.pages < 1 or args.offset < 0 or (args.limit is not None and args.limit < 1):
        parser.error("Pages and limit must be positive. Offset must be zero or higher.")
    try:
        rows = crawl(args.pages, args.limit, args.offset)
    except (OSError, ValueError) as error:
        parser.exit(1, f"CNBC crawl stopped: {error}\n")
    if not rows:
        parser.exit(1, "CNBC returned no article text. The existing CSV was kept.\n")
    write_csv(args.output, rows)
    print(f"Saved {len(rows)} CNBC articles to {args.output}")


if __name__ == "__main__":
    main()
