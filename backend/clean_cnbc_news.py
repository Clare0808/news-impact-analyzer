"""Clean the English CNBC news crawled into result/CNBC_news.csv.

Output goes to result/cleaned/ (a sub-folder, so news.py's "result/*_news.csv"
glob does not pick it up twice):
    result/cleaned/CNBC_news_clean.csv   same columns + ArticleType
    result/cleaned/cleaning_report.txt   how many times each rule fired

Usage:  python clean_cnbc_news.py [input.csv] [output_dir]
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE / "result" / "CNBC_news.csv"
DEFAULT_OUTPUT_DIR = BASE / "result" / "cleaned"
FIELDS = ("Source", "Category", "SubCategory", "Url", "Header", "CreateTime", "Content", "ArticleType")

# ---------------------------------------------------------------- Unicode
CHAR_MAP = str.maketrans({
    " ": " ",   # no-break space
    "‘": "'", "’": "'",   # curly single quotes / apostrophe
    "“": '"', "”": '"',   # curly double quotes
    "″": '"',   # double prime
    "…": "...",
})

# ------------------------------------------------- in-text noise (anywhere)
# Stock-chart widget text: "<TICKER> <n><D|W|M|Y> mountain" + an optional caption.
# Captions seen: "Nvidia." / "Nvidia stock chart" / "Anthropic's stock" / "AMD, 1-day" /
# "Intel 1 month" / "Nvidia's latest movements." / "Palo Alto Networks stock chart."
# The caption is only removed when it has one of these shapes, so a real sentence
# right after the widget ("NVDA 1M mountain Earlier on Monday ...") is kept.
NAMES = r"[A-Z][\w&\-]*(?: [A-Z][\w&\-]*){0,2}"
WIDGET_CAPTION = (
    rf" {NAMES}(?:(?:'s)? stock chart|(?:'s)? stock|, \d+-day| \d+ (?:day|week|month|year)s?"
    rf"|'s latest movements)\.?"
    rf"| {NAMES}\."
)
TICKER_WIDGET = re.compile(
    rf"\b[A-Z][A-Z0-9.=\-]{{0,9}} \d+[DWMY] mountain(?:{WIDGET_CAPTION})?(?=\s|$)"
)
# Investing Club livestream promo at the top of "Morning Meeting" recaps
CLUB_PROMO = re.compile(
    r'Every weekday, the CNBC Investing Club with Jim Cramer holds a "Morning Meeting" livestream at [^.]*?a\.m\. ET\.\s*'
)
# Morning Squawk newsletter intro
NEWSLETTER_INTRO = re.compile(
    r"This is CNBC's Morning Squawk newsletter\. Subscribe here to receive future editions in your inbox\.\s*"
    r"(?:Hello, this is [^.]{1,60}? with today's edition of Morning Squawk\.\s*)?"
)
# Space left before punctuation where a hyperlink used to be
SPACE_BEFORE_POSSESSIVE = re.compile(r"(?<=\w) ('s)\b")
SPACE_BEFORE_PUNCT = re.compile(r"""(?<=[\w%)"'$]) ([,.;:!?])(?=\s|$|["'])""")

# ---------------------------------------- trailing boilerplate (end of text)
TAIL_RULES = [
    # "WATCH: <video title>" link at the very end
    ("watch_video_link", re.compile(r"\s*WATCH ?: [^\n]{0,200}$")),
    # Corrections / clarifications / editor's notes (last ~600 chars only)
    ("correction_note", re.compile(r"\s*(?:Correction|Clarification|Editor's note): [^\n]{0,600}$")),
    # "— CNBC's A, B and C contributed to this report. Jack Sommers edited this edition."
    ("contributor_credit", re.compile(
        r"\s*(?:[—–-]\s*(?:CNBC's\s+)?|CNBC's\s+)[A-Z][^—–.]{0,300}?\s+(?:also\s+)?"
        r"contributed to (?:this|the) (?:report|article|story)\.?"
        r"(?:\s+[A-Z][\w'\-]+ [A-Z][\w'\-]+ edited this edition\.)?\s*$")),
    # Jim Cramer / Investing Club promo + disclaimer block
    ("investing_club_footer", re.compile(
        r"\s*Sign up now for the CNBC Investing Club to follow Jim Cramer's every move.*$", re.S)),
    ("investing_club_disclosure", re.compile(
        r"\s*\(?(?:Jim Cramer's Charitable Trust is (?:long|short)[^)]*?)?"
        r"\(?See here for a full list of the stocks\.\)?.*$", re.S)),
    ("investing_club_disclosure", re.compile(
        r"\s*As a subscriber to the CNBC Investing Club with Jim Cramer.*$", re.S)),
    # "X's CNBC stock page is at www... You can find all of CNBC's coverage of X here: <link list>"
    ("coverage_link_list", re.compile(
        r"\s*(?:[A-Z][\w,. ]{0,60}?'s CNBC stock page is at \S+\s*)?"
        r"You can find all of CNBC's coverage of .*$", re.S)),
]

WHITESPACE = re.compile(r"\s+")


def normalize(text: str, stats: Counter) -> str:
    text = text.translate(CHAR_MAP)
    text = WHITESPACE.sub(" ", text).strip()
    for name, pattern in (("space_before_possessive", SPACE_BEFORE_POSSESSIVE),
                          ("space_before_punct", SPACE_BEFORE_PUNCT)):
        text, n = pattern.subn(r"\1", text)
        stats[name] += n
    return text


def clean_content(text: str, stats: Counter, removed: list[str]) -> str:
    # Map Unicode first so the rules below only need ASCII quotes;
    # normalize() then counts 0 for content, so count here.
    stats["unicode_chars_mapped"] += sum(text.count(ch) for ch in " ‘’“”″…")
    text = text.translate(CHAR_MAP)
    text = WHITESPACE.sub(" ", text).strip()

    for name, pattern in (("ticker_widget", TICKER_WIDGET), ("newsletter_intro", NEWSLETTER_INTRO),
                          ("investing_club_promo", CLUB_PROMO)):
        for m in pattern.finditer(text):
            removed.append(f"[{name}] {m.group().strip()}")
        text, n = pattern.subn(" ", text)
        stats[name] += n

    # Strip trailing boilerplate repeatedly: blocks can be stacked
    # (e.g. credit line, then clarification, then WATCH link).
    changed = True
    while changed:
        changed = False
        for name, pattern in TAIL_RULES:
            m = pattern.search(text)
            if m:
                removed.append(f"[{name}] {m.group().strip()[:300]}")
                text = text[:m.start()].rstrip()
                stats[name] += 1
                changed = True

    return normalize(text, stats)


def article_type(header: str, content: str) -> str:
    if "Morning Squawk newsletter" in content:
        return "newsletter"
    if "Transcript" in header:
        return "transcript"
    if "Cramer" in header or "CNBC Investing Club" in content:
        return "opinion"
    return "news"


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    with src.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    stats: Counter = Counter()
    types: Counter = Counter()
    log: list[str] = []
    cleaned, seen_urls = [], set()
    chars_before = chars_after = 0

    for row in rows:
        url = row["Url"].strip()
        if not row["Content"].strip():
            stats["dropped_empty_content"] += 1
            log.append(f"\n=== DROPPED (empty content): {row['Header']}")
            continue
        if url in seen_urls:
            stats["dropped_duplicate_url"] += 1
            continue
        seen_urls.add(url)

        removed: list[str] = []
        kind = article_type(row["Header"], row["Content"])
        content = clean_content(row["Content"], stats, removed)
        header = normalize(row["Header"], Counter())
        chars_before += len(row["Content"])
        chars_after += len(content)
        types[kind] += 1
        if removed:
            log.append(f"\n=== {header}")
            log.extend(f"  - {r}" for r in removed)
        cleaned.append({
            "Source": row["Source"].strip(), "Category": row["Category"].strip(),
            "SubCategory": row["SubCategory"].strip(), "Url": url, "Header": header,
            "CreateTime": row["CreateTime"].strip(), "Content": content, "ArticleType": kind,
        })

    out_csv = out_dir / "CNBC_news_clean.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(cleaned)

    words = sorted(len(r["Content"].split()) for r in cleaned)
    summary = [
        f"input : {src}",
        f"output: {out_csv}",
        f"rows  : {len(rows)} -> {len(cleaned)}",
        f"chars : {chars_before} -> {chars_after} ({chars_before - chars_after} removed)",
        f"words per article: min {words[0]}, median {words[len(words)//2]}, max {words[-1]}",
        "", "ArticleType:", *(f"  {k:<12}{v}" for k, v in types.most_common()),
        "", "Rule hits:", *(f"  {k:<28}{v}" for k, v in sorted(stats.items())),
    ]
    report = out_dir / "cleaning_report.txt"
    report.write_text("\n".join(summary) + "\n\n----- removed text per article -----" + "\n".join(log) + "\n",
                      encoding="utf-8")
    print("\n".join(summary))
    print(f"report: {report}")


if __name__ == "__main__":
    main()
