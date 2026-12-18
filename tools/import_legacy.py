#!/usr/bin/env python3
"""Import the public BLOG 8 articles into Firefly Markdown.

The legacy site rendered a small, predictable HTML subset.  This script walks
that HTML, converts it to GitHub-flavoured Markdown, keeps the original
``/posts/<slug>/`` URLs and downloads every referenced local image into
``public/`` at the exact path the old site used.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

SITE = "https://blog8.cc.cd"
ARTICLES = [
    "2026-08-15-knowledge-os",
    "2026-08-12-ptc",
    "2026-08-06-8kw",
    "2026-07-28-",
    "2026-07-28--1",
    "2026-07-28-adc",
    "2026-07-28-uds",
    "welcome",
    "static-blog",
    "small-tools",
]

VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}

BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "details",
    "div",
    "dl",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "summary",
    "table",
    "ul",
}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict[str, str] | None = None, parent=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list[Node | str] = []
        self.parent = parent

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Node {self.tag} {self.attrs}>"


class DomParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if data:
            self.stack[-1].children.append(data)


def has_class(node: Node, name: str) -> bool:
    return name in node.attrs.get("class", "").split()


def find(node: Node, tag: str | None = None, cls: str | None = None) -> Node | None:
    for child in node.children:
        if not isinstance(child, Node):
            continue
        if (tag is None or child.tag == tag) and (cls is None or has_class(child, cls)):
            return child
        found = find(child, tag, cls)
        if found is not None:
            return found
    return None


def find_all(node: Node, tag: str | None = None, cls: str | None = None) -> list[Node]:
    out: list[Node] = []
    for child in node.children:
        if not isinstance(child, Node):
            continue
        if (tag is None or child.tag == tag) and (cls is None or has_class(child, cls)):
            out.append(child)
        out.extend(find_all(child, tag, cls))
    return out


def text_content(node: Node | str) -> str:
    if isinstance(node, str):
        return node
    return "".join(text_content(c) for c in node.children)


def clean_text(value: str) -> str:
    value = value.replace("\u200b", "").replace("\xa0", " ")
    value = re.sub(r"[ \t\r\n\f\v]+", " ", value)
    return value.strip()


def esc_text(value: str) -> str:
    value = value.replace("\\", "\\\\")
    value = re.sub(r"([`*_\[\]<>])", r"\\\1", value)
    return value


def inline_text(value: str) -> str:
    value = value.replace("\u200b", "").replace("\xa0", " ")
    value = re.sub(r"\s+", " ", value)
    return esc_text(value)


def inline(node: Node | str, *, in_link: bool = False) -> str:
    if isinstance(node, str):
        return inline_text(node)

    tag = node.tag
    if tag == "br":
        return "<br>"
    if tag == "img":
        src = node.attrs.get("src", "").strip()
        alt = clean_text(node.attrs.get("alt", ""))
        if not src:
            return ""
        return f"![{alt}]({src})"
    if tag == "code":
        code = text_content(node)
        ticks = "`"
        while ticks in code:
            ticks += "`"
        pad = " " if code.startswith("`") or code.endswith("`") else ""
        return f"{ticks}{pad}{code}{pad}{ticks}"
    if tag == "strong" or tag == "b":
        return f"**{inline_children(node)}**"
    if tag == "em" or tag == "i":
        return f"*{inline_children(node)}*"
    if tag == "del" or tag == "s":
        return f"~~{inline_children(node)}~~"
    if tag == "mark":
        return f"=={inline_children(node)}=="
    if tag == "kbd":
        return f"<kbd>{inline_children(node)}</kbd>"
    if tag == "sup":
        return f"<sup>{inline_children(node)}</sup>"
    if tag == "sub":
        return f"<sub>{inline_children(node)}</sub>"
    if tag == "a":
        href = node.attrs.get("href", "").strip()
        label = inline_children(node).strip()
        if not href or href.startswith("#"):
            return label
        if not label:
            label = href
        return f"[{label}]({href})"
    if tag in BLOCK_TAGS:
        # A block element encountered in inline context: flatten it.
        return inline_children(node)
    return inline_children(node)


def inline_children(node: Node, *, in_link: bool = False) -> str:
    parts = [inline(c) for c in node.children]
    text = "".join(parts)
    # Collapse the whitespace introduced by pretty-printed HTML but keep
    # explicit spaces that were already inside the text.
    text = re.sub(r"[ \t\r\n]+", " ", text)
    text = re.sub(r" +([，。；：、！？）】》,.;:!?)])", r"\1", text)
    return text.strip()


def indent_lines(text: str, prefix: str) -> str:
    return "\n".join(prefix + line if line else prefix.rstrip() for line in text.splitlines())


def render_children(node: Node) -> str:
    blocks: list[str] = []
    for child in node.children:
        rendered = render_block(child)
        if rendered:
            blocks.append(rendered.strip("\n"))
    return "\n\n".join(b for b in blocks if b.strip())


def render_block(node: Node | str) -> str:
    if isinstance(node, str):
        text = clean_text(node)
        return esc_text(text) if text else ""

    tag = node.tag
    if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        level = int(tag[1])
        return f"{'#' * level} {inline_children(node)}"
    if tag == "p":
        return inline_children(node)
    if tag in {"ul", "ol"}:
        return render_list(node)
    if tag == "pre":
        return render_pre(node)
    if tag == "table":
        return render_table(node)
    if tag == "blockquote":
        body = render_children(node)
        return indent_lines(body, "> ")
    if tag == "hr":
        return "---"
    if tag == "details":
        summary = find(node, "summary")
        summary_text = inline_children(summary) if summary else ""
        parts = []
        if summary_text:
            parts.append(f"**{summary_text}**")
        for child in node.children:
            if isinstance(child, Node) and child.tag == "summary":
                continue
            rendered = render_block(child)
            if rendered:
                parts.append(rendered)
        return "\n\n".join(parts)
    if tag == "figure":
        return render_children(node)
    if tag == "figcaption":
        text = inline_children(node)
        return f"*{text}*" if text else ""
    if tag == "img":
        return inline(node)
    if tag == "br":
        return ""
    if tag in {"div", "section", "article", "header", "footer", "main", "aside", "nav", "form", "fieldset"}:
        return render_children(node)
    if tag in {"dl"}:
        return render_children(node)
    if tag in {"dt"}:
        return f"**{inline_children(node)}**"
    if tag in {"dd"}:
        return f": {inline_children(node)}"
    if tag in {"summary"}:
        return inline_children(node)
    # Unknown inline element (including inline markup handled by ``inline``).
    return inline(node)


def render_list(node: Node) -> str:
    ordered = node.tag == "ol"
    lines: list[str] = []
    index = 1
    for child in node.children:
        if not isinstance(child, Node) or child.tag != "li":
            continue
        marker = f"{index}. " if ordered else "- "
        content_parts: list[str] = []
        inline_buf: list[str] = []
        nested: list[str] = []

        def flush_inline() -> None:
            if inline_buf:
                value = "".join(inline_buf).strip()
                if value:
                    content_parts.append(value)
                inline_buf.clear()

        for item in child.children:
            if isinstance(item, Node) and item.tag in {"ul", "ol"}:
                flush_inline()
                nested.append(render_list(item))
                continue
            if isinstance(item, Node) and item.tag in BLOCK_TAGS:
                flush_inline()
                rendered = render_block(item)
                if rendered.strip():
                    content_parts.append(rendered.strip("\n"))
                continue
            if isinstance(item, Node):
                inline_buf.append(inline(item))
            else:
                inline_buf.append(inline(item))
        flush_inline()

        content = "\n\n".join(content_parts).strip()
        if not content and not nested:
            index += 1
            continue
        if content:
            body = content.splitlines()
            lines.append(marker + body[0])
            pad = " " * len(marker)
            for line in body[1:]:
                lines.append(pad + line if line else "")
        for nested_block in nested:
            for line in nested_block.splitlines():
                lines.append("    " + line if line else "")
        index += 1
    return "\n".join(lines)


def render_pre(node: Node) -> str:
    code_node = find(node, "code")
    target = code_node if code_node is not None else node
    code = text_content(target)
    code = code.replace("\r\n", "\n").replace("\r", "\n")
    language = ""
    classes = target.attrs.get("class", "").split()
    for cls in classes:
        if cls.startswith("language-"):
            language = cls[len("language-") :]
            break
    fence = "```"
    while fence in code:
        fence += "`"
    return f"{fence}{language}\n{code.rstrip()}\n{fence}"


def render_table(node: Node) -> str:
    rows: list[list[str]] = []
    header: list[str] | None = None
    for tr in find_all(node, "tr"):
        cells = [c for c in tr.children if isinstance(c, Node) and c.tag in {"th", "td"}]
        values = []
        for cell in cells:
            value = inline_children(cell)
            value = value.replace("|", "\\|")
            value = value.replace("\n", "<br>")
            values.append(value.strip())
        if not values:
            continue
        if header is None and any(c.tag == "th" for c in cells):
            header = values
        else:
            rows.append(values)
    if header is None:
        if not rows:
            return ""
        header = rows.pop(0)
    elif not any(cell.strip() for cell in header) and rows:
        # The legacy renderer emitted an empty ``<thead>`` row before the real
        # header row; promote that row instead of rendering a blank header.
        header = rows.pop(0)
    width = len(header)
    rows = [r + [""] * (width - len(r)) for r in rows if len(r) <= width]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * width) + " |"]
    for row in rows:
        out.append("| " + " | ".join(row[:width]) + " |")
    return "\n".join(out)


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def parse_article(path: Path) -> dict:
    parser = DomParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    article = find(parser.root, "article", "post-page")
    if article is None:
        raise RuntimeError(f"no article element in {path}")
    header = find(article, "header")
    prose = find(article, "div", "prose")
    if header is None or prose is None:
        raise RuntimeError(f"no header/prose in {path}")

    title = clean_text(text_content(find(header, "h1"))) if find(header, "h1") else ""
    description = ""
    for p in find_all(header, "p"):
        description = inline_children(p)
        if description:
            break
    category = ""
    meta = find(header, "div", "article-meta")
    if meta is not None:
        span = find(meta, "span")
        if span is not None:
            category = clean_text(text_content(span))
    time_node = find(header, "time")
    published = time_node.attrs.get("datetime", "") if time_node else ""
    tags = []
    tag_box = find(header, "div", "post-tags")
    if tag_box is not None:
        for a in find_all(tag_box, "a"):
            value = clean_text(text_content(a))
            if value:
                tags.append(value)
        if not tags:
            for span in find_all(tag_box, "span"):
                value = clean_text(text_content(span))
                if value:
                    tags.append(value)

    body = render_children(prose).strip()
    # Remove the repeated outer title if the legacy page did not have one.
    return {
        "title": title,
        "description": description,
        "category": category,
        "published": published,
        "tags": tags,
        "body": body,
    }


def collect_images(body: str) -> list[str]:
    found = re.findall(r"!\[[^\]]*\]\(([^)\s]+)", body)
    out = []
    for src in found:
        if src.startswith(SITE):
            src = src[len(SITE) :]
        if src.startswith("/") and src not in out:
            out.append(src)
    return out


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size > 0:
        return
    tmp = target.with_suffix(target.suffix + ".part")
    result = subprocess.run(
        [
            "curl.exe",
            "-L",
            "-sS",
            "--ssl-no-revoke",
            "--retry",
            "5",
            "--retry-all-errors",
            "--retry-delay",
            "2",
            "--max-time",
            "90",
            "-o",
            str(tmp),
            url,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"download failed ({result.returncode}): {url}\n{result.stderr}")
    tmp.replace(target)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="project root")
    ap.add_argument("--cache", default="", help="directory with cached article HTML")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    cache = Path(args.cache).resolve() if args.cache else None
    posts_dir = root / "src" / "content" / "posts"
    posts_dir.mkdir(parents=True, exist_ok=True)

    report = []
    for slug in ARTICLES:
        if cache:
            cached = cache / f"{slug}.html"
            if cached.exists():
                source = cached
            else:
                source = cache / f"{slug.replace('/', '_')}.html"
        else:
            source = None
        if source is None or not source.exists():
            tmp = root / ".cache" / "legacy" / f"{slug}.html"
            download(f"{SITE}/posts/{slug}/", tmp)
            source = tmp

        data = parse_article(source)
        if not data["title"]:
            data["title"] = slug
        if not data["description"]:
            data["description"] = clean_text(re.sub(r"[#*`>\[\]!]", "", data["body"]))[:120]

        images = collect_images(data["body"])
        for src in images:
            download(SITE + src, root / "public" / src.lstrip("/"))

        published = data["published"][:10] if data["published"] else "1970-01-01"
        front = [
            "---",
            f"title: {yaml_string(data['title'])}",
            f"published: {published}",
            f"description: {yaml_string(data['description'])}",
            f"category: {yaml_string(data['category'])}",
            "tags: " + json.dumps(data["tags"], ensure_ascii=False),
            "draft: false",
            "---",
            "",
        ]
        target = posts_dir / f"{slug}.md"
        target.write_text("\n".join(front) + data["body"] + "\n", encoding="utf-8")
        report.append(
            {
                "slug": slug,
                "title": data["title"],
                "published": published,
                "category": data["category"],
                "tags": data["tags"],
                "images": len(images),
                "markdown_chars": len(data["body"]),
                "file": str(target.relative_to(root)),
            }
        )
        print(f"[ok] {slug:28s} {data['title']} ({len(images)} images, {len(data['body'])} chars)")

    (root / "tools" / "legacy-import-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nImported {len(report)} articles into {posts_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
