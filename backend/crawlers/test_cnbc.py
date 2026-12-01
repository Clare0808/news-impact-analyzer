import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

from . import CNBC_crawler as crawler


class CnbcCrawlerTests(unittest.TestCase):
    @patch.object(crawler.time, "sleep")
    @patch.object(crawler, "fetch")
    def test_crawl_writes_a_usable_article_and_skips_empty_or_duplicate_rows(self, fetch, _sleep):
        asset = {
            "title": "Chip sales rise",
            "url": "https://www.cnbc.com/example.html",
            "datePublished": "2026-11-25T06:29:46+0000",
        }
        listing = {"data": {"assetList": {"assets": [
            {**asset, "url": "https://www.cnbc.com/video.html"},
            asset,
            asset,
        ], "pagination": {"pageSize": 24}}}}
        html = b'<script>window.__s_data = {"x":[{"name":"articleBody","data":{"articleBodyText":"Orders rose."}}]};</script>'
        fetch.side_effect = [json.dumps(listing).encode(), b"<html></html>", html]

        rows = crawler.crawl(pages=1, limit=None, offset=0)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "CNBC_news.csv"
            crawler.write_csv(path, rows)
            with path.open(encoding="utf-8", newline="") as file:
                rows_from_disk = list(csv.DictReader(file))

        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(len(rows_from_disk), 1)
        self.assertEqual(rows_from_disk[0]["Source"], "CNBC")
        self.assertEqual(rows_from_disk[0]["Content"], "Orders rose.")

    @patch.object(crawler, "fetch", side_effect=HTTPError(crawler.API_URL, 403, "Forbidden", {}, None))
    def test_access_denied_keeps_existing_csv(self, _fetch):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "CNBC_news.csv"
            path.write_bytes(b"existing dataset")
            with patch("sys.argv", ["CNBC_crawler.py", "--pages", "1", "--output", str(path)]):
                with self.assertRaises(SystemExit), patch("sys.stderr"):
                    crawler.main()
            self.assertEqual(path.read_bytes(), b"existing dataset")
