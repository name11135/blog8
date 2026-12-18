from pathlib import Path
import re, collections, sys

root = Path(sys.argv[1])
pub = root / "public"
posts = root / "src/content/posts"
for p in sorted(posts.glob("*.md")):
    s = p.read_text(encoding="utf8")
    body = s.split("---", 2)[2] if s.startswith("---") else s
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", body)
    missing = [i for i in imgs if i.startswith("/") and not (pub / i.lstrip("/")).exists()]
    h = len(re.findall(r"^#{1,6} ", body, re.M))
    tb = len(re.findall(r"^\|", body, re.M))
    fc = body.count("```") // 2
    html = collections.Counter(re.findall(r"<(/?[a-zA-Z][a-zA-Z0-9]*)", body)).most_common(4)
    print(f"{p.name:32} chars={len(body):6} h={h:3} table_rows={tb:3} fences={fc:2} imgs={len(imgs):3} missing={len(missing)} html={html}")
    if missing:
        print("  missing:", missing[:6])
