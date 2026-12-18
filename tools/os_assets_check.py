from pathlib import Path
import re, sys, collections

root = Path(sys.argv[1])
kn = root / "os-src/knowledge"
img_re = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
ref_re = re.compile(r"<img[^>]+src=[\"']([^\"']+)")
ext = collections.Counter()
missing = []
total = 0
for m in kn.rglob("*.md"):
    t = m.read_text(encoding="utf8", errors="replace")
    for u in img_re.findall(t) + ref_re.findall(t):
        total += 1
        if u.startswith(("http://", "https://", "data:")):
            ext[u.split("/")[2]] += 1
        else:
            target = (m.parent / u.split("#")[0]).resolve()
            if not target.exists():
                missing.append((str(m.relative_to(kn)), u))
print("image refs", total, "external hosts", ext.most_common(10), "missing local", len(missing))
for x in missing[:15]:
    print(" ", x)
