from pathlib import Path
import re, sys

f = Path(sys.argv[1])
s = f.read_text(encoding="utf8")
print("exists", f.exists(), "size", len(s))
print("id=_20 double:", 'id="_20"' in s, "single:", "id='_20'" in s)
m = re.search(r'<h[1-6][^>]*id=["\']_20["\'][^>]*>.*?</h[1-6]>', s, re.S)
print("match:", m.group(0)[:140] if m else None)
ids = re.findall(r'<h[1-6][^>]*\sid=["\']([^"\']+)["\']', s)
print("total heading ids", len(ids), "sample", ids[18:24], "_20 present:", "_20" in ids)
m2 = re.search(r'href="#_20"', s)
print("permalink to _20:", bool(m2))
