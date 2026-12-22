#!/usr/bin/env python3
"""
post_next.py: posts the next approved gallery to Grain, once a day, at that day's planned slot.

Runs 3 times a day (9am, 3pm, 8pm Singapore). Each run checks schedule.json:
  "is today's slot the one running now, and nothing posted yet today?" -> post. Otherwise do nothing.

Queue: queue/<NN_name>/ with photos (01.jpg, 02.jpg ...) and caption.txt
  caption.txt line 1 = title, the rest = description (#hashtags become tags).
  location.json (optional) = {"name": "Delft", "value": "<h3 cell>", "address": {"locality": "Delft", "country": "NL"}}
Needs env: ATP_HANDLE, ATP_APP_PASSWORD (GitHub secrets). Optional: FORCE=1 to post now.
"""
import json, os, re, sys, mimetypes
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests
from PIL import Image

ROOT = Path(__file__).parent
SGT = timezone(timedelta(hours=8))
SLOTS = {"09": 9, "15": 15, "20": 20}


def now_sgt():
    return datetime.now(SGT)


def current_slot(t):
    # cron runs at :07 past 01, 07, 12 UTC; GitHub can run up to ~1h late
    for name, h in SLOTS.items():
        if h <= t.hour < h + 3:
            return name
    return None


def load(p, default):
    f = ROOT / p
    return json.loads(f.read_text()) if f.exists() else default


def save(p, data):
    (ROOT / p).write_text(json.dumps(data, indent=2))


def tag_facets(text):
    facets, b = [], text.encode()
    for m in re.finditer(rb"#(\w+)", b):
        facets.append({"index": {"byteStart": m.start(), "byteEnd": m.end()},
                       "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": m.group(1).decode()}]})
    return facets


class PDS:
    def __init__(self, handle, pw):
        r = requests.post("https://bsky.social/xrpc/com.atproto.server.createSession",
                          json={"identifier": handle, "password": pw}, timeout=30)
        r.raise_for_status()
        s = r.json()
        self.did, self.jwt = s["did"], s["accessJwt"]
        svc = [x for x in s["didDoc"]["service"] if x["id"].endswith("atproto_pds")][0]
        self.base = svc["serviceEndpoint"].rstrip("/") + "/xrpc/"
        self.h = {"Authorization": f"Bearer {self.jwt}"}

    def blob(self, path):
        mime = mimetypes.guess_type(path)[0] or "image/jpeg"
        r = requests.post(self.base + "com.atproto.repo.uploadBlob", data=Path(path).read_bytes(),
                          headers={**self.h, "Content-Type": mime}, timeout=120)
        r.raise_for_status()
        return r.json()["blob"]

    def create(self, collection, record):
        r = requests.post(self.base + "com.atproto.repo.createRecord", headers=self.h, timeout=60,
                          json={"repo": self.did, "collection": collection, "record": record})
        r.raise_for_status()
        return r.json()["uri"]


def post_gallery(folder):
    lines = (folder / "caption.txt").read_text().strip().split("\n")
    title, desc = lines[0].strip(), "\n".join(lines[1:]).strip()
    photos = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not photos:
        raise SystemExit(f"No photos in {folder}")
    pds = PDS(os.environ["ATP_HANDLE"], os.environ["ATP_APP_PASSWORD"])
    ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    rec = {"$type": "social.grain.gallery", "title": title, "description": desc,
           "facets": tag_facets(desc), "langs": ["en"], "createdAt": ts}
    loc = folder / "location.json"
    if loc.exists():
        L = json.loads(loc.read_text())
        rec["location"] = {"name": L["name"], "value": L["value"]}
        if L.get("address"):
            rec["address"] = L["address"]
    gallery = pds.create("social.grain.gallery", rec)
    for i, p in enumerate(photos):
        w, h = Image.open(p).size
        photo = pds.create("social.grain.photo", {
            "$type": "social.grain.photo", "photo": pds.blob(p), "alt": "",
            "aspectRatio": {"width": w, "height": h}, "createdAt": ts})
        pds.create("social.grain.gallery.item", {
            "$type": "social.grain.gallery.item", "gallery": gallery, "item": photo,
            "position": i, "createdAt": ts})
    return gallery


def main():
    t = now_sgt()
    today = t.strftime("%Y-%m-%d")
    schedule, posted = load("schedule.json", {}), load("posted.json", [])
    force = os.environ.get("FORCE") == "1"
    if any(p["date"] == today for p in posted) and not force:
        print("Already posted today."); return
    slot = current_slot(t)
    if not force and (schedule.get(today) != slot):
        print(f"Not now: today's slot={schedule.get(today)}, this run={slot}."); return
    done = {p["folder"] for p in posted}
    queue = sorted(d for d in (ROOT / "queue").iterdir() if d.is_dir() and d.name not in done)
    if not queue:
        print("Queue empty."); return
    folder = queue[0]
    uri = post_gallery(folder)
    posted.append({"date": today, "slot": slot or "manual", "posted_at": t.isoformat(),
                   "folder": folder.name, "uri": uri})
    save("posted.json", posted)
    print(f"Posted {folder.name} -> {uri}")


if __name__ == "__main__":
    main()
