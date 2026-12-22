#!/usr/bin/env python3
"""plan.py: makes schedule.json, one post a day for N days, slots shuffled so each of
9am / 3pm / 8pm gets an equal share (10 each over 30 days). Run once: python3 plan.py --days 30"""
import argparse, json, random
from datetime import datetime, timedelta, timezone
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=30)
ap.add_argument("--start", help="YYYY-MM-DD, default tomorrow (SGT)"); a = ap.parse_args()
sgt = timezone(timedelta(hours=8))
start = datetime.strptime(a.start, "%Y-%m-%d") if a.start else datetime.now(sgt) + timedelta(days=1)
slots = (["09", "15", "20"] * (a.days // 3 + 1))[:a.days]; random.shuffle(slots)
plan = {(start + timedelta(days=i)).strftime("%Y-%m-%d"): s for i, s in enumerate(slots)}
Path(__file__).with_name("schedule.json").write_text(json.dumps(plan, indent=2))
for d, s in plan.items(): print(d, s + ":00 SGT")
