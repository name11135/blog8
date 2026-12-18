"""Shrink the MkDocs search index for the BLOG 8 /os/ sub-site.

The upstream Knowledge OS has 1,153 long Markdown documents (18.8 M chars, 60% of
which is fenced code). The stock Material search plugin emits one entry per
heading: 46,580 entries and a 66 MB search_index.json, which Cloudflare Pages
refuses to serve (> 25 MiB per asset).

This script rewrites the index to one entry per page (still with every heading
title in the searchable text) and drops fenced code from the searchable body,
keeping the full text search useful while bringing search_index.json under 10 MB.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ZW = "\u200b"
TAG_RE = re.compile(r"<[^>]+>")
PRE_RE = re.compile(r"<pre>.*?</pre>", re.S)
WS_RE = re.compile(r"\s+")


def strip_html(text: str) -> str:
    return TAG_RE.sub("", text)


def drop_code(text: str) -> str:
    return PRE_RE.sub(" ", text)


def clean(text: str) -> str:
    return WS_RE.sub(" ", text).strip()


def main() -> int:
    index_path = Path(sys.argv[1])
    cap = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    raw = index_path.read_text(encoding="utf8")
    data = json.loads(raw)
    config = data["config"]

    pages: dict[str, dict] = {}
    order: list[str] = []
    for entry in data["docs"]:
        loc = entry.get("location", "")
        base = loc.split("#", 1)[0]
        title = clean(strip_html(entry.get("title", "")))
        text = entry.get("text", "")
        if base not in pages:
            pages[base] = {"location": base, "title": title, "text": text}
            order.append(base)
        else:
            # Keep section headings searchable after merging.
            if title:
                pages[base]["text"] += "\n" + title
            pages[base]["text"] += "\n" + text
        # Remember tags / boost if the first section carried them.
        for key in ("tags", "boost"):
            if key in entry and key not in pages[base]:
                pages[base][key] = entry[key]

    docs = []
    for base in order:
        page = pages[base]
        text = clean(drop_code(strip_html(page["text"])))
        if cap and len(text) > cap:
            text = text[:cap]
        doc = {"location": page["location"], "title": page["title"], "text": text}
        if "tags" in page:
            doc["tags"] = page["tags"]
        docs.append(doc)

    out = json.dumps({"config": config, "docs": docs}, ensure_ascii=False, separators=(",", ":"))
    index_path.write_text(out, encoding="utf8")
    mb_before = len(raw.encode("utf8")) / 1e6
    mb_after = len(out.encode("utf8")) / 1e6
    print(f"[search-index] {len(data['docs'])} entries -> {len(docs)} pages; {mb_before:.2f} MB -> {mb_after:.2f} MB (cap={cap})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
