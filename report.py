#!/usr/bin/env python3
"""report.py: after the test, compares slots. Tries Grain's public API for favourites and
comments; if that fails, fill favs/comments into posted.json by hand and run again."""
import json, statistics as st
from pathlib import Path
import requests
posted = json.loads(Path(__file__).with_name("posted.json").read_text())
for p in posted:
    if "favs" in p: continue
    try:
        r = requests.get("https://grain.social/xrpc/social.grain.gallery.getGallery",
                         params={"uri": p["uri"]}, timeout=20).json()
        g = r.get("gallery", r)
        p["favs"], p["comments"] = g.get("favCount", 0), g.get("commentCount", 0)
    except Exception as e:
        print("could not read", p["folder"], e)
by = {}
for p in posted:
    if "favs" in p: by.setdefault(p["slot"], []).append(p["favs"] + 2 * p["comments"])
print("slot  posts  avg score (favs + 2×comments)")
for s in sorted(by): print(f"{s}:00  {len(by[s]):5}  {st.mean(by[s]):.1f}")
Path(__file__).with_name("posted.json").write_text(json.dumps(posted, indent=2))
