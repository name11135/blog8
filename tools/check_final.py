import json, re, sys
from pathlib import Path

root = Path(sys.argv[1])
d = json.loads((root / "dist/os/search/search_index.json").read_text(encoding="utf8"))
print("search docs", len(d["docs"]))
print("total text chars", sum(len(x["text"]) for x in d["docs"]))
for x in d["docs"][:2]:
    print(" ", x["location"], "|", x["title"][:30], "|", len(x["text"]))

s = (root / "dist/os/index.html").read_text(encoding="utf8")
hits = re.findall(r"https://blog8\.cc\.cd[^\"'< ]*", s)
print("blog8 links in os index:", sorted(set(hits)))
print("search index url in js:", "search_index.json" in (root / "dist/os/assets/javascripts/bundle.a5f9d56c.min.js").read_text(encoding="utf8", errors="replace"))
